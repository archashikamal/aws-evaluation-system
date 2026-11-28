import { useEffect, useState } from "react";
import api from "../api.js";
import { btnPrimary, btnSecondary, EmptyState, ErrorNotice, Spinner } from "../components/ui.jsx";

// Evaluator page: list evaluations (AI-recommended vs final marks) and review them.
export default function Evaluator() {
  const [rows, setRows] = useState([]);
  const [selected, setSelected] = useState(null); // evaluation_id being reviewed
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  function load() {
    setLoading(true);
    api
      .get("/evaluations")
      .then((res) => setRows(res.data))
      .catch(() => setError("Could not load evaluations. Is the backend running?"))
      .finally(() => setLoading(false));
  }
  useEffect(load, []);

  const current = rows.find((r) => r.evaluation_id === selected);

  return (
    <section className="mx-auto max-w-6xl px-4 py-10">
      <h1 className="text-3xl font-bold">Evaluator</h1>
      <p className="mt-1 text-slate-600">
        Marks from the AI are only <strong>AI-recommended</strong>. Accept or override them to set the final marks.
      </p>

      {loading && <Spinner />}
      {error && <ErrorNotice>{error}</ErrorNotice>}
      {!loading && !error && rows.length === 0 && (
        <EmptyState title="No evaluations yet">Evaluations appear here after students submit answers.</EmptyState>
      )}

      {rows.length > 0 && (
        <div className="mt-6 overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="px-4 py-3">Student</th>
                <th className="px-4 py-3">Question</th>
                <th className="px-4 py-3">AI-recommended</th>
                <th className="px-4 py-3">Final</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3"></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.evaluation_id} className={`border-t border-slate-100 ${r.evaluation_id === selected ? "bg-indigo-50" : ""}`}>
                  <td className="px-4 py-3">{r.student_id}</td>
                  <td className="max-w-xs truncate px-4 py-3" title={r.question_text}>{r.question_text}</td>
                  <td className="px-4 py-3">{r.ai_recommended_marks ?? "–"} / {r.max_marks}</td>
                  <td className="px-4 py-3 font-medium">{r.final_marks ?? "–"}</td>
                  <td className="px-4 py-3">
                    <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${r.status === "reviewed" ? "bg-green-100 text-green-700" : "bg-amber-100 text-amber-700"}`}>
                      {r.status === "reviewed" ? "Reviewed" : "Pending review"}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button onClick={() => setSelected(r.evaluation_id)} className="font-medium text-indigo-600 hover:underline">
                      {r.status === "reviewed" ? "Edit" : "Review"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {current && (
        <ReviewForm
          key={current.evaluation_id} // reset the form when a different row is chosen
          row={current}
          onSaved={() => { load(); setSelected(null); }}
          onCancel={() => setSelected(null)}
        />
      )}
    </section>
  );
}

// Form to accept the AI-recommended marks or override them, with a comment.
function ReviewForm({ row, onSaved, onCancel }) {
  const [marks, setMarks] = useState(String(row.final_marks ?? row.ai_recommended_marks ?? 0));
  const [comment, setComment] = useState(row.comment ?? "");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function save(finalMarks) {
    const value = Number(finalMarks);
    if (finalMarks === "" || Number.isNaN(value) || value < 0 || value > row.max_marks) {
      setError(`Marks must be a number between 0 and ${row.max_marks}.`);
      return;
    }
    setSaving(true);
    setError("");
    try {
      await api.put(`/evaluations/${row.evaluation_id}/review`, { final_marks: value, comment: comment.trim() || null });
      onSaved();
    } catch (e) {
      setError(e.response?.data?.detail || "Could not save the review.");
      setSaving(false);
    }
  }

  return (
    <div className="mt-6 rounded-xl border border-indigo-200 bg-white p-6">
      <h2 className="font-semibold">Review: {row.student_id}</h2>
      <p className="mt-1 text-sm text-slate-500">{row.question_text}</p>

      <h3 className="mt-4 text-sm font-medium text-slate-700">Student answer</h3>
      <p className="mt-1 max-h-48 overflow-y-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-3 text-sm">{row.answer_text}</p>

      {row.summary_feedback && (
        <p className="mt-3 text-sm"><span className="font-medium">AI feedback:</span> {row.summary_feedback}</p>
      )}
      <p className="mt-3 text-sm">
        AI-recommended marks: <strong>{row.ai_recommended_marks ?? "–"} / {row.max_marks}</strong>
      </p>

      <div className="mt-4 grid gap-4 sm:grid-cols-[10rem_1fr]">
        <label className="text-sm font-medium">
          Final marks
          <input
            type="number" min="0" max={row.max_marks} step="0.25"
            value={marks} onChange={(e) => setMarks(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
          />
        </label>
        <label className="text-sm font-medium">
          Comment (optional)
          <textarea
            rows={2} value={comment} onChange={(e) => setComment(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
          />
        </label>
      </div>

      {error && <ErrorNotice>{error}</ErrorNotice>}

      <div className="mt-4 flex flex-wrap gap-3">
        <button
          disabled={saving || row.ai_recommended_marks == null}
          onClick={() => save(String(row.ai_recommended_marks))}
          className="rounded-lg bg-green-600 px-4 py-2 font-semibold text-white hover:bg-green-700 disabled:opacity-50"
        >
          Accept AI marks
        </button>
        <button
          disabled={saving}
          onClick={() => save(marks)}
          className={btnPrimary}
        >
          Save final marks
        </button>
        <button onClick={onCancel} className={btnSecondary}>
          Cancel
        </button>
      </div>
    </div>
  );
}
