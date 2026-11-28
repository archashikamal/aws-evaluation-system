// Small shared UI pieces so loading / error / empty states look the same on every page.

export function Spinner({ label = "Loading…" }) {
  return (
    <div className="mt-8 flex items-center gap-3 text-slate-600" role="status">
      <span className="h-5 w-5 animate-spin rounded-full border-2 border-indigo-200 border-t-indigo-600" />
      <span>{label}</span>
    </div>
  );
}

export function ErrorNotice({ children }) {
  return (
    <div className="mt-6 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">
      {children}
    </div>
  );
}

export function EmptyState({ title, children }) {
  return (
    <div className="mt-8 rounded-xl border border-dashed border-slate-300 bg-white px-6 py-10 text-center">
      <p className="font-semibold">{title}</p>
      {children && <p className="mt-1 text-sm text-slate-600">{children}</p>}
    </div>
  );
}

// Primary button styles, shared so buttons match across pages
export const btnPrimary =
  "rounded-lg bg-indigo-600 px-4 py-2 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50";
export const btnSecondary = "rounded-lg border border-slate-300 px-4 py-2 font-semibold hover:bg-slate-50";
