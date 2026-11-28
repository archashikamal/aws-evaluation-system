import { Bar, BarChart, Cell, ResponsiveContainer, XAxis, YAxis } from "recharts";

// Static example data shown on the landing page (not real student data).
const concepts = [
  { name: "Light energy converted", coverage: 100, status: "Covered" },
  { name: "Chlorophyll absorbs sunlight", coverage: 50, status: "Partial" },
  { name: "Produces glucose & oxygen", coverage: 0, status: "Missing" },
];

const barColor = { 100: "#16a34a", 50: "#f59e0b", 0: "#ef4444" };

// Example of the feedback report a student receives.
export default function SampleFeedbackCard() {
  return (
    <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">Sample feedback</p>
      <h3 className="mt-1 font-semibold">Explain photosynthesis in plants.</h3>

      <div className="mt-4 flex items-end justify-between">
        <div>
          <p className="text-3xl font-bold text-indigo-700">
            6.25<span className="text-lg text-slate-400"> / 10</span>
          </p>
          <span className="mt-1 inline-block rounded-full bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-700">
            AI-recommended
          </span>
        </div>
        <p className="text-sm text-slate-500">Relevance 8/10</p>
      </div>

      {/* Concept coverage chart */}
      <div className="mt-4 h-28" aria-label="Concept coverage chart">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={concepts} layout="vertical" margin={{ left: 0, right: 8, top: 0, bottom: 0 }}>
            <XAxis type="number" domain={[0, 100]} hide />
            <YAxis type="category" dataKey="name" width={150} tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
            <Bar dataKey="coverage" radius={4} barSize={12} isAnimationActive={false}>
              {concepts.map((c) => (
                <Cell key={c.name} fill={barColor[c.coverage]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <ul className="mt-3 space-y-1 text-sm">
        <li><span className="font-medium text-green-700">Strength:</span> Clear explanation of light absorption.</li>
        <li><span className="font-medium text-amber-700">Improve:</span> Mention the products of photosynthesis.</li>
      </ul>
      <p className="mt-3 text-xs text-slate-400">Final marks are decided by your teacher.</p>
    </div>
  );
}
