import { useEffect, useState } from "react";
import {
  CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import api from "../api.js";
import { btnPrimary, EmptyState, ErrorNotice, Spinner } from "../components/ui.jsx";
import useStudentId from "../hooks/useStudentId.js";

const pct = (marks, max) => (marks == null || !max ? null : Math.round((marks / max) * 1000) / 10);

// Student dashboard: score history, average concept coverage, most-missed concepts.
export default function Dashboard() {
  const [studentId, setStudentId] = useStudentId();
  const [input, setInput] = useState(studentId);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  // Load the dashboard whenever the saved student ID changes
  useEffect(() => {
    if (!studentId) return;
    setLoading(true);
    setError("");
    api
      .get(`/dashboard/student/${encodeURIComponent(studentId)}`)
      .then((res) => setData(res.data))
      .catch(() => setError("Could not load the dashboard. Is the backend running?"))
      .finally(() => setLoading(false));
  }, [studentId]);

  function handleSubmit(e) {
    e.preventDefault();
    setStudentId(input.trim());
  }

  // Largest miss count, used to scale the bars
  const maxMissed = Math.max(1, ...(data?.most_missed_concepts || []).map((c) => c.times_missed));

  // Oldest first for the line chart; scores shown as % of max so different questions compare
  const chartData = data
    ? [...data.history].reverse().map((h, i) => ({
        attempt: `#${i + 1}`,
        "AI-recommended %": pct(h.ai_recommended_marks, h.max_marks),
        "Final %": pct(h.final_marks, h.max_marks),
      }))
    : [];

  return (
    <section className="mx-auto max-w-6xl px-4 py-10">
      <h1 className="text-3xl font-bold">Student Dashboard</h1>

      <form onSubmit={handleSubmit} className="mt-4 flex max-w-md gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Enter your student ID"
          aria-label="Student ID"
          className="flex-1 rounded-lg border border-slate-300 px-3 py-2"
        />
        <button className={btnPrimary}>Load</button>
      </form>

      {!studentId && <EmptyState title="No student ID yet">Enter a student ID above to see your progress.</EmptyState>}
      {loading && <Spinner />}
      {error && <ErrorNotice>{error}</ErrorNotice>}

      {data && !loading && (
        data.history.length === 0 ? (
          <EmptyState title={`No submissions yet for “${data.student_id}”`}>
            Answer a question and your history will show up here.
          </EmptyState>
        ) : (
          <div className="mt-8 space-y-6">
            <div className="grid gap-4 sm:grid-cols-3">
              <Stat label="Submissions" value={data.history.length} />
              <Stat
                label="Average concept coverage"
                value={data.average_concept_coverage_pct == null ? "–" : `${data.average_concept_coverage_pct}%`}
              />
              <Stat label="Reviewed by teacher" value={data.history.filter((h) => h.final_marks != null).length} />
            </div>

            <Card title="Score history" note="Percent of maximum marks. AI-recommended marks are not final until a teacher reviews them.">
              <ResponsiveContainer width="100%" height={280}>
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="attempt" />
                  <YAxis domain={[0, 100]} unit="%" />
                  <Tooltip />
                  <Legend />
                  <Line type="linear" dataKey="AI-recommended %" stroke="#6366f1" strokeWidth={2} connectNulls />
                  <Line type="linear" dataKey="Final %" stroke="#16a34a" strokeWidth={2} connectNulls />
                </LineChart>
              </ResponsiveContainer>
            </Card>

            <Card title="Most frequently missed concepts">
              {data.most_missed_concepts.length === 0 ? (
                <p className="text-slate-600">No missed concepts. Nice work!</p>
              ) : (
                // Plain list with bars: long concept text stays readable (a chart axis overlapped it)
                <ul className="space-y-4">
                  {data.most_missed_concepts.map((c) => (
                    <li key={c.concept_text}>
                      <div className="flex justify-between gap-4 text-sm">
                        <span>{c.concept_text}</span>
                        <span className="shrink-0 font-medium text-red-600">missed {c.times_missed}×</span>
                      </div>
                      <div className="mt-1 h-2 rounded bg-slate-100">
                        <div
                          className="h-2 rounded bg-red-500"
                          style={{ width: `${(c.times_missed / maxMissed) * 100}%` }}
                        />
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
        )
      )}
    </section>
  );
}

function Stat({ label, value }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="mt-1 text-3xl font-bold text-indigo-700">{value}</p>
    </div>
  );
}

function Card({ title, note, children }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5">
      <h2 className="font-semibold">{title}</h2>
      {note && <p className="mb-3 text-xs text-slate-500">{note}</p>}
      <div className="mt-3">{children}</div>
    </div>
  );
}
