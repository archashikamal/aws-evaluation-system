import { Link } from "react-router-dom";

// Placeholder for pages that are not built yet.
export default function ComingSoon({ title }) {
  return (
    <section className="mx-auto max-w-3xl px-4 py-24 text-center">
      <h1 className="text-3xl font-bold">{title}</h1>
      <p className="mt-3 text-slate-600">This page is coming soon.</p>
      <Link to="/" className="mt-6 inline-block font-medium text-indigo-600 hover:underline">
        ← Back to home
      </Link>
    </section>
  );
}
