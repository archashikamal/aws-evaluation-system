import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../api.js";
import { btnPrimary, ErrorNotice, Spinner } from "../components/ui.jsx";
import useStudentId from "../hooks/useStudentId.js";

const statusStyle = {
  covered: "bg-green-100 text-green-700",
  partial: "bg-amber-100 text-amber-700",
  missing: "bg-red-100 text-red-700",
};

// Answer one question: type text or upload a file, submit, then see AI feedback.
export default function Answer() {
  const { id } = useParams();
  const [studentId, setStudentId] = useStudentId();
  const [question, setQuestion] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [step, setStep] = useState("idle"); // idle | submitting | evaluating
  const [error, setError] = useState("");
  const [warning, setWarning] = useState("");
  const [result, setResult] = useState(null);

  useEffect(() => {
    api
      .get(`/questions/${id}`)
      .then((res) => setQuestion(res.data))
      .catch((e) => setLoadError(e.response?.status === 404 ? "Question not found." : "Could not load the question. Is the backend running?"));
  }, [id]);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setWarning("");
    if (!studentId.trim()) return setError("Enter your student ID first.");
    if (!file && !text.trim()) return setError("Write an answer or choose a file.");

    try {
      // 1. Save the submission (multipart so a file can be included)
      setStep("submitting");
      const form = new FormData();
      form.append("question_id", id);
      form.append("student_id", studentId.trim());
      if (file) form.append("file", file);
      else form.append("answer_text", text);
      const sub = await api.post("/submissions", form);
      if (sub.data.s3_warning) setWarning(sub.data.s3_warning);

      // 2. Ask the AI to evaluate it
      setStep("evaluating");
      const ev = await api.post(`/evaluations/${sub.data.id}`);
      setResult(ev.data);
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Something went wrong. Please try again.");
    } finally {
      setStep("idle");
    }
  }

  if (loadError) return <Page><ErrorNotice>{loadError}</ErrorNotice><BackLink /></Page>;
  if (!question) return <Page><Spinner /></Page>;

  const busy = step !== "idle";

  return (
    <Page>
      <BackLink />
      <h1 className="mt-3 text-2xl font-bold">{question.text}</h1>
      <p className="mt-1 text-sm text-slate-500">{question.max_marks} marks</p>

      {result ? (
        <Feedback result={result} maxMarks={question.max_marks} warning={warning} onAgain={() => { setResult(null); setText(""); setFile(null); }} />
      ) : (
        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <label className="block text-sm font-medium">
            Student ID
            <input
              value={studentId}
              onChange={(e) => setStudentId(e.target.value)}
              disabled={busy}
              className="mt-1 w-full max-w-xs rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <label className="block text-sm font-medium">
            Your answer
            <textarea
              rows={8}
              value={text}
              onChange={(e) => setText(e.target.value)}
              disabled={busy || !!file}
              placeholder={file ? "Using the uploaded file instead" : "Type your answer here…"}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 disabled:bg-slate-100"
            />
          </label>

          <div className="text-sm">
            <label className="font-medium">
              …or upload a file (PDF, DOCX or TXT, max 5 MB)
              <input
                type="file"
                accept=".pdf,.docx,.txt"
                disabled={busy}
                onChange={(e) => setFile(e.target.files[0] || null)}
                className="mt-1 block w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-slate-100 file:px-3 file:py-2"
              />
            </label>
            {file && (
              <button type="button" onClick={() => setFile(null)} className="mt-1 text-indigo-600 hover:underline">
                Remove file
              </button>
            )}
          </div>

          {error && <ErrorNotice>{error}</ErrorNotice>}
          {busy && <Spinner label={step === "submitting" ? "Saving your answer…" : "AI is evaluating your answer…"} />}

          <button disabled={busy} className={btnPrimary}>Submit for evaluation</button>
        </form>
      )}
    </Page>
  );
}

function Page({ children }) {
  return <section className="mx-auto max-w-3xl px-4 py-10">{children}</section>;
}

function BackLink() {
  return <Link to="/questions" className="text-sm font-medium text-indigo-600 hover:underline">← All questions</Link>;
}

// Shows the AI feedback. Marks are AI-recommended only.
function Feedback({ result, maxMarks, warning, onAgain }) {
  const fb = result.feedback_json || {};
  return (
    <div className="mt-6 space-y-5">
      {warning && <ErrorNotice>{warning}</ErrorNotice>}

      <div className="rounded-xl border border-slate-200 bg-white p-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="text-4xl font-bold text-indigo-700">
              {result.suggested_marks}<span className="text-xl text-slate-400"> / {maxMarks}</span>
            </p>
            <span className="mt-1 inline-block rounded-full bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-700">
              AI-recommended
            </span>
          </div>
          <div className="text-right text-sm text-slate-500">
            <p>Relevance {result.relevance_score}/10</p>
            <p>Completeness {result.completeness_pct}%</p>
          </div>
        </div>
        <p className="mt-4 text-sm text-slate-600">
          These marks are a recommendation only. A teacher reviews them and decides your final grade.
        </p>
        {fb.summary_feedback && <p className="mt-3">{fb.summary_feedback}</p>}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="font-semibold">Key concepts</h2>
        <ul className="mt-3 space-y-3">
          {(fb.concepts || []).map((c) => (
            <li key={c.concept_text} className="text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${statusStyle[c.status]}`}>{c.status}</span>
                <span className="text-slate-500">{c.marks_awarded} marks</span>
              </div>
              <p className="mt-1">{c.concept_text}</p>
              {c.evidence && <p className="mt-0.5 italic text-slate-500">“{c.evidence}”</p>}
            </li>
          ))}
        </ul>
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <ListCard title="Strengths" items={fb.strengths} color="text-green-700" />
        <ListCard title="Improvements" items={fb.improvements} color="text-amber-700" />
      </div>
      {fb.factual_errors?.length > 0 && <ListCard title="Possible factual errors" items={fb.factual_errors} color="text-red-700" />}

      <div className="flex flex-wrap gap-3">
        <button onClick={onAgain} className={btnPrimary}>Try again</button>
        <Link to="/dashboard" className="rounded-lg border border-slate-300 px-4 py-2 font-semibold hover:bg-slate-50">View dashboard</Link>
      </div>
    </div>
  );
}

function ListCard({ title, items = [], color }) {
  if (!items.length) return null;
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6">
      <h2 className={`font-semibold ${color}`}>{title}</h2>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
        {items.map((t, i) => <li key={i}>{t}</li>)}
      </ul>
    </div>
  );
}
