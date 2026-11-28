import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api.js";
import { EmptyState, ErrorNotice, Spinner } from "../components/ui.jsx";

// Question bank: pick a question to answer.
export default function Questions() {
  const [questions, setQuestions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/questions")
      .then((res) => setQuestions(res.data))
      .catch(() => setError("Could not load questions. Is the backend running?"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <section className="mx-auto max-w-6xl px-4 py-10">
      <h1 className="text-3xl font-bold">Questions</h1>
      <p className="mt-1 text-slate-600">Choose a question and write your answer.</p>

      {loading && <Spinner />}
      {error && <ErrorNotice>{error}</ErrorNotice>}
      {!loading && !error && questions.length === 0 && (
        <EmptyState title="No questions yet">Ask your teacher to add some, or run `python seed.py` in backend/.</EmptyState>
      )}

      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {questions.map((q) => (
          <Link
            key={q.id}
            to={`/questions/${q.id}`}
            className="rounded-xl border border-slate-200 bg-white p-5 transition hover:border-indigo-300 hover:shadow"
          >
            <p className="font-semibold">{q.text}</p>
            <p className="mt-3 text-sm text-slate-500">
              {q.max_marks} marks · {q.concepts.length} key concepts
            </p>
            <p className="mt-3 text-sm font-medium text-indigo-600">Answer this question →</p>
          </Link>
        ))}
      </div>
    </section>
  );
}
