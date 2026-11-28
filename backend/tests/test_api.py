"""API endpoint tests (Bedrock and S3 mocked)."""
from app.services import s3_service
from tests.conftest import GOOD_ANSWER, model_reply


def submit(client, qid, text=GOOD_ANSWER, student="s1"):
    return client.post("/submissions", json={"question_id": qid, "student_id": student, "answer_text": text})


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_cors_allows_vite_origin(client):
    r = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"


# ---------- POST /submissions ----------
def test_submit_text(client, question_id):
    r = submit(client, question_id)
    assert r.status_code == 201
    assert r.json()["answer_text"] == GOOD_ANSWER
    assert r.json()["s3_key"] is None


def test_typed_answer_is_archived_in_s3(client, question_id, monkeypatch):
    calls = []
    monkeypatch.setattr(s3_service, "is_configured", lambda: True)
    monkeypatch.setattr(
        s3_service, "upload_file", lambda data, name, ctype=None: calls.append((data, name, ctype)) or "submissions/t.txt"
    )
    r = submit(client, question_id)
    assert r.status_code == 201
    assert r.json()["s3_key"] == "submissions/t.txt" and r.json()["s3_warning"] is None
    assert calls == [(GOOD_ANSWER.encode(), "answer.txt", "text/plain; charset=utf-8")]


def test_typed_answer_s3_failure_still_saves(client, question_id, monkeypatch):
    def boom(*a, **k):
        raise s3_service.S3UploadError("bucket down")
    monkeypatch.setattr(s3_service, "is_configured", lambda: True)
    monkeypatch.setattr(s3_service, "upload_file", boom)
    r = submit(client, question_id)
    assert r.status_code == 201 and r.json()["s3_key"] is None
    assert "bucket down" in r.json()["s3_warning"]


def test_invalid_typed_answer_is_not_uploaded(client, question_id, monkeypatch):
    monkeypatch.setattr(s3_service, "is_configured", lambda: True)
    monkeypatch.setattr(s3_service, "upload_file", lambda *a, **k: (_ for _ in ()).throw(AssertionError("uploaded")))
    assert submit(client, question_id, text="   ").status_code == 422
    assert submit(client, 999).status_code == 404


def test_submit_unknown_question(client):
    assert submit(client, 999).status_code == 404


def test_submit_validation_errors(client, question_id):
    assert client.post("/submissions", json={"question_id": question_id}).status_code == 422
    assert submit(client, question_id, text="   ").status_code == 422
    assert client.post("/submissions", data={"question_id": "abc", "student_id": "s"}).status_code == 422
    assert client.post("/submissions", data={"question_id": question_id, "student_id": ""}).status_code == 422


def test_submit_file_stores_in_s3(client, question_id, monkeypatch):
    monkeypatch.setattr(s3_service, "upload_file", lambda data, name, ctype=None: "submissions/abc.txt")
    r = client.post("/submissions", data={"question_id": question_id, "student_id": "s1"},
                    files={"file": ("answer.txt", GOOD_ANSWER.encode(), "text/plain")})
    assert r.status_code == 201
    assert r.json()["s3_key"] == "submissions/abc.txt"
    assert r.json()["s3_warning"] is None


def test_s3_failure_still_saves_submission(client, question_id, monkeypatch):
    def boom(*args, **kwargs):
        raise s3_service.S3UploadError("bucket down")
    monkeypatch.setattr(s3_service, "upload_file", boom)
    r = client.post("/submissions", data={"question_id": question_id, "student_id": "s1"},
                    files={"file": ("answer.txt", GOOD_ANSWER.encode())})
    assert r.status_code == 201
    assert r.json()["s3_key"] is None
    assert "bucket down" in r.json()["s3_warning"]
    assert r.json()["answer_text"] == GOOD_ANSWER


def test_upload_rejects_bad_type_size_and_empty(client, question_id, monkeypatch):
    monkeypatch.setattr(s3_service, "upload_file", lambda *a, **k: "k")
    form = {"question_id": question_id, "student_id": "s1"}
    assert client.post("/submissions", data=form, files={"file": ("a.exe", b"x")}).status_code == 422
    big = client.post("/submissions", data=form, files={"file": ("a.txt", b"x" * (5 * 1024 * 1024 + 1))})
    assert big.status_code == 422 and "too large" in big.json()["detail"]
    blank = client.post("/submissions", data=form, files={"file": ("a.txt", b"   ")})
    assert blank.status_code == 422 and "No text" in blank.json()["detail"]


# ---------- POST/GET /evaluations ----------
def test_evaluate_and_fetch(client, question_id, fake_model):
    sid = submit(client, question_id).json()["id"]
    fake_model.replies = [model_reply(marks=(5, 2.5, 0))]
    r = client.post(f"/evaluations/{sid}")
    assert r.status_code == 201
    body = r.json()
    assert body["suggested_marks"] == 7.5
    assert body["marks_label"] == "AI-recommended"
    assert body["status"] == "pending_review"
    assert body["review"] is None
    assert client.get(f"/evaluations/{body['id']}").json()["suggested_marks"] == 7.5


def test_evaluate_missing_submission(client):
    assert client.post("/evaluations/999").status_code == 404
    assert client.get("/evaluations/999").status_code == 404


def test_evaluate_short_answer_skips_model(client, question_id, fake_model):
    sid = submit(client, question_id, text="no idea").json()["id"]
    r = client.post(f"/evaluations/{sid}")
    assert r.status_code == 201 and r.json()["suggested_marks"] == 0
    assert fake_model.calls == []


def test_evaluate_bad_model_json_returns_502(client, question_id, fake_model):
    sid = submit(client, question_id).json()["id"]
    fake_model.replies = ["garbage", "more garbage"]
    r = client.post(f"/evaluations/{sid}")
    assert r.status_code == 502
    # nothing half-saved
    assert client.get("/evaluations/1").status_code == 404


def test_evaluate_aws_error_returns_502(client, question_id, monkeypatch):
    from botocore.exceptions import ClientError
    from app.services import bedrock_service

    def boom(*a, **k):
        raise ClientError({"Error": {"Code": "AccessDenied", "Message": "no"}}, "Converse")
    monkeypatch.setattr(bedrock_service, "call_model", boom)
    sid = submit(client, question_id).json()["id"]
    assert client.post(f"/evaluations/{sid}").status_code == 502


def test_evaluate_question_without_rubric(client, fake_model):
    from app import models
    from app.database import SessionLocal
    db = SessionLocal()
    q = models.Question(text="Q?", max_marks=5)
    db.add(q); db.commit(); qid = q.id; db.close()
    sid = submit(client, qid).json()["id"]
    assert client.post(f"/evaluations/{sid}").status_code == 422


# ---------- PUT /evaluations/{id}/review ----------
def test_review_sets_final_marks_and_updates(client, question_id, fake_model):
    sid = submit(client, question_id).json()["id"]
    fake_model.replies = [model_reply()]
    eid = client.post(f"/evaluations/{sid}").json()["id"]

    r = client.put(f"/evaluations/{eid}/review", json={"final_marks": 8, "comment": "good"})
    assert r.status_code == 200 and r.json()["final_marks"] == 8

    # changing their mind updates the same decision
    client.put(f"/evaluations/{eid}/review", json={"final_marks": 6})
    detail = client.get(f"/evaluations/{eid}").json()
    assert detail["status"] == "reviewed"
    assert detail["review"]["final_marks"] == 6
    assert detail["suggested_marks"] == 10  # AI value untouched


def test_review_validation(client, question_id, fake_model):
    sid = submit(client, question_id).json()["id"]
    fake_model.replies = [model_reply()]
    eid = client.post(f"/evaluations/{sid}").json()["id"]
    assert client.put(f"/evaluations/{eid}/review", json={"final_marks": 11}).status_code == 422
    assert client.put(f"/evaluations/{eid}/review", json={"final_marks": -1}).status_code == 422
    assert client.put("/evaluations/999/review", json={"final_marks": 1}).status_code == 404


def test_list_evaluations_shows_ai_and_final_marks(client, question_id, fake_model):
    assert client.get("/evaluations").json() == []
    s1 = submit(client, question_id, student="a").json()["id"]
    s2 = submit(client, question_id, student="b").json()["id"]
    fake_model.replies = [model_reply(), model_reply(marks=(5, 0, 0))]
    e1 = client.post(f"/evaluations/{s1}").json()["id"]
    client.post(f"/evaluations/{s2}")
    client.put(f"/evaluations/{e1}/review", json={"final_marks": 9, "comment": "nice"})

    rows = client.get("/evaluations").json()
    assert [r["student_id"] for r in rows] == ["b", "a"]  # newest first
    assert rows[0]["ai_recommended_marks"] == 5 and rows[0]["final_marks"] is None
    assert rows[1]["ai_recommended_marks"] == 10 and rows[1]["final_marks"] == 9
    assert rows[1]["comment"] == "nice" and rows[1]["status"] == "reviewed"


# ---------- Dashboard ----------
def test_dashboard_empty_student(client):
    body = client.get("/dashboard/student/nobody").json()
    assert body["history"] == [] and body["average_concept_coverage_pct"] is None


def test_dashboard_history_coverage_and_missed(client, question_id, fake_model):
    s1 = submit(client, question_id).json()["id"]
    s2 = submit(client, question_id).json()["id"]
    # one all-covered evaluation, one with concept 3 missing
    fake_model.replies = [
        model_reply(),
        model_reply(marks=(5, 2.5, 0)).replace('"covered", "evidence": "x", "marks_awarded": 0',
                                              '"missing", "evidence": "", "marks_awarded": 0'),
    ]
    e1 = client.post(f"/evaluations/{s1}").json()["id"]
    client.post(f"/evaluations/{s2}")
    client.put(f"/evaluations/{e1}/review", json={"final_marks": 9})

    body = client.get("/dashboard/student/s1").json()
    assert len(body["history"]) == 2
    by_sub = {h["submission_id"]: h for h in body["history"]}
    assert by_sub[s1]["final_marks"] == 9 and by_sub[s1]["status"] == "reviewed"
    assert by_sub[s2]["final_marks"] is None and by_sub[s2]["ai_recommended_marks"] == 7.5
    # coverage: eval1 = 100%, eval2 = 2/3 -> average ~83.3
    assert body["average_concept_coverage_pct"] == 83.3
    assert body["most_missed_concepts"] == [{"concept_text": "Produces glucose and oxygen", "times_missed": 1}]


def test_dashboard_only_includes_that_student(client, question_id):
    submit(client, question_id, student="s1")
    submit(client, question_id, student="s2")
    assert len(client.get("/dashboard/student/s1").json()["history"]) == 1
    assert client.get("/dashboard/student/s1").json()["history"][0]["status"] == "not_evaluated"


# ---------- Questions ----------
def test_create_list_get_question(client):
    body = {"text": "What is IAM?", "max_marks": 5,
            "concepts": [{"concept_text": "users and roles", "weight": 2}], "reference_answers": ["IAM manages access."]}
    created = client.post("/questions", json=body)
    assert created.status_code == 201 and created.json()["concepts"][0]["weight"] == 2
    qid = created.json()["id"]
    assert client.get(f"/questions/{qid}").json()["text"] == "What is IAM?"
    assert [q["id"] for q in client.get("/questions").json()] == [qid]
    assert client.get("/questions/999").status_code == 404


def test_create_question_validation(client):
    assert client.post("/questions", json={"text": "  "}).status_code == 422
    assert client.post("/questions", json={"text": "Q", "max_marks": 0}).status_code == 422
    bad = {"text": "Q", "concepts": [{"concept_text": "x", "weight": 0}]}
    assert client.post("/questions", json=bad).status_code == 422
