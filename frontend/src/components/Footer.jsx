import { Link } from "react-router-dom";

export default function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-8 text-sm text-slate-500 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="font-semibold text-slate-700">AnswerLens</p>
          <p>AI-based descriptive answer evaluation and feedback.</p>
          <p className="mt-1">Marks shown are AI-recommended. A teacher decides the final grade.</p>
        </div>
        <div className="flex gap-4">
          <Link to="/questions" className="hover:text-indigo-700">Questions</Link>
          <Link to="/dashboard" className="hover:text-indigo-700">Dashboard</Link>
          <Link to="/evaluator" className="hover:text-indigo-700">Evaluator</Link>
        </div>
        <p>© {new Date().getFullYear()} AnswerLens</p>
      </div>
    </footer>
  );
}
