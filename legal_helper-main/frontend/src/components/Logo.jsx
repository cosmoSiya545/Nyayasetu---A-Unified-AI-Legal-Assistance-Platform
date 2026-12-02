import { Link } from "react-router-dom";

export default function Logo({ to = "/", light = false, className = "" }) {
  return (
    <Link to={to} className={`inline-flex items-center gap-2.5 ${className}`}>
      <span className="seal h-9 w-9 text-xl">§</span>
      <span className={`font-serif text-xl font-semibold tracking-tight ${light ? "text-white" : "text-ink-900"}`}>
        Nyaya<span className="text-brass-500">Setu</span>
      </span>
    </Link>
  );
}
