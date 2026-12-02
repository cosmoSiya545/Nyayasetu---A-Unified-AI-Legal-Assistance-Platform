import Logo from "./Logo.jsx";
import { DOMAINS } from "../utils/constants";
import { Link } from "react-router-dom";

export default function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="container-page grid gap-8 py-12 md:grid-cols-4">
        <div className="md:col-span-2">
          <Logo />
          <p className="mt-3 max-w-sm text-sm text-slate-500">
            Plain-language legal information and guidance for everyday matters in India — tenant,
            consumer, harassment and RTI.
          </p>
        </div>
        <div>
          <h4 className="font-sans text-sm font-semibold text-ink-900">Domains</h4>
          <ul className="mt-3 space-y-2 text-sm text-slate-500">
            {DOMAINS.map((d) => (
              <li key={d.key}>{d.label}</li>
            ))}
          </ul>
        </div>
        <div>
          <h4 className="font-sans text-sm font-semibold text-ink-900">Platform</h4>
          <ul className="mt-3 space-y-2 text-sm text-slate-500">
            <li><Link to="/faq" className="hover:text-ink-800">Help & FAQ</Link></li>
            <li><Link to="/login" className="hover:text-ink-800">Log in</Link></li>
            <li><Link to="/register" className="hover:text-ink-800">Create account</Link></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-slate-100">
        <div className="container-page flex flex-col items-start justify-between gap-2 py-5 text-xs text-slate-400 sm:flex-row sm:items-center">
          <p>© {new Date().getFullYear()} NyayaSetu. General information only — not legal advice.</p>
          <p>Built for educational purposes.</p>
        </div>
      </div>
    </footer>
  );
}
