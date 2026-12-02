import Spinner from "./Spinner.jsx";

export default function FullScreenLoader({ label = "Loading…" }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-slate-50 text-ink-700">
      <span className="seal h-12 w-12 text-2xl">§</span>
      <div className="flex items-center gap-2 text-sm">
        <Spinner /> {label}
      </div>
    </div>
  );
}
