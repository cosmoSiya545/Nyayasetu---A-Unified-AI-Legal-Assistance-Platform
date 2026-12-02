import { Link } from "react-router-dom";
import { ShieldCheck, Scale, FileText } from "lucide-react";
import Logo from "./Logo.jsx";

export default function AuthShell({ title, subtitle, children }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      {/* Brand panel */}
      <div className="relative hidden overflow-hidden bg-ink-900 lg:flex lg:flex-col lg:justify-between lg:p-12">
        <div className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-brand-600/20 blur-3xl" />
        <div className="pointer-events-none absolute bottom-0 left-0 select-none font-serif text-[22rem] leading-none text-white/[0.03]">
          §
        </div>
        <Logo light />
        <div className="relative">
          <h2 className="max-w-md font-serif text-4xl font-semibold leading-tight text-white">
            Understand your rights in plain language.
          </h2>
          <p className="mt-4 max-w-md text-slate-300">
            Guidance you can trust for tenant, consumer, harassment and RTI matters — with the exact
            law and the right government portal for each situation.
          </p>
          <ul className="mt-8 space-y-3 text-sm text-slate-300">
            <li className="flex items-center gap-3"><Scale size={18} className="text-brass-400" /> Grounded in cited legal provisions</li>
            <li className="flex items-center gap-3"><ShieldCheck size={18} className="text-brass-400" /> Points you to the correct official portal</li>
            <li className="flex items-center gap-3"><FileText size={18} className="text-brass-400" /> Simplifies dense legal documents</li>
          </ul>
        </div>
        <p className="relative text-xs text-slate-400">General information only — not legal advice.</p>
      </div>

      {/* Form panel */}
      <div className="flex flex-col justify-center bg-slate-50 px-5 py-10 sm:px-10">
        <div className="mx-auto w-full max-w-md">
          <div className="mb-8 lg:hidden">
            <Logo />
          </div>
          <h1 className="font-serif text-3xl font-semibold text-ink-900">{title}</h1>
          {subtitle && <p className="mt-2 text-sm text-slate-500">{subtitle}</p>}
          <div className="mt-8">{children}</div>
          <p className="mt-8 text-center text-xs text-slate-400">
            <Link to="/" className="hover:text-ink-700">← Back to home</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
