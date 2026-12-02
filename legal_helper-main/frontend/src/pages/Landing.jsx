import { Link } from "react-router-dom";
import {
  ArrowRight,
  MessageSquareText,
  Building2,
  FileText,
  BookOpen,
  MapPin,
  ShieldCheck,
} from "lucide-react";
import Button from "../components/ui/Button.jsx";
import { DOMAINS, DISCLAIMER_TEXT } from "../utils/constants";

const STEPS = [
  {
    icon: MessageSquareText,
    title: "Describe your situation",
    body: "Ask in your own words. We identify the legal domain and the complexity of your issue.",
  },
  {
    icon: BookOpen,
    title: "Get grounded answers",
    body: "Read plain-language guidance backed by the exact statute and section that applies.",
  },
  {
    icon: MapPin,
    title: "Act through the right portal",
    body: "We point you to the official government portal and the documents you'll need.",
  },
];

export default function Landing() {
  return (
    <div className="bg-white">
      {/* Hero */}
      <section className="relative overflow-hidden bg-ink-900">
        <div className="pointer-events-none absolute -right-40 -top-40 h-[32rem] w-[32rem] rounded-full bg-brand-600/20 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-32 left-1/4 select-none font-serif text-[28rem] leading-none text-white/[0.03]">
          §
        </div>
        <div className="container-page relative py-20 lg:py-28">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3 py-1 text-xs font-medium text-slate-200">
              <ShieldCheck size={14} className="text-brass-400" />
              Legal information for everyday India
            </span>
            <h1 className="mt-6 font-serif text-4xl font-semibold leading-[1.1] text-white sm:text-5xl lg:text-6xl">
              Know your rights.
              <br />
              <span className="text-brass-400">Take the right step.</span>
            </h1>
            <p className="mt-6 max-w-xl text-lg text-slate-300">
              Plain-language guidance on tenant, consumer, harassment and RTI matters — grounded in
              real law and linked to the official portals that resolve them.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button to="/register" size="lg">
                Get started free <ArrowRight size={18} />
              </Button>
              <Button to="/login" size="lg" variant="outline" className="!border-white/20 !bg-white/5 !text-white hover:!bg-white/10">
                Log in
              </Button>
            </div>
            <p className="mt-6 text-xs text-slate-400">
              No cost. General information only — not a substitute for a lawyer.
            </p>
          </div>
        </div>
      </section>

      {/* Domains */}
      <section className="container-page py-20">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="font-serif text-3xl font-semibold text-ink-900">Four areas we cover well</h2>
          <p className="mt-3 text-slate-500">
            Each answer is scoped to the domain that fits your problem, with the specific provisions
            that apply.
          </p>
        </div>
        <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {DOMAINS.map((d) => {
            const Icon = d.icon;
            return (
              <div key={d.key} className="card p-6 transition-shadow hover:shadow-card">
                <span className={`inline-flex h-11 w-11 items-center justify-center rounded-xl ring-1 ${d.chip}`}>
                  <Icon size={20} />
                </span>
                <h3 className="mt-4 font-serif text-lg font-semibold text-ink-900">{d.label}</h3>
                <p className="mt-2 text-sm text-slate-500">{d.blurb}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* How it works */}
      <section className="bg-parchment py-20">
        <div className="container-page">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="font-serif text-3xl font-semibold text-ink-900">How it works</h2>
            <p className="mt-3 text-slate-500">From a plain question to a concrete next step.</p>
          </div>
          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {STEPS.map((s, i) => {
              const Icon = s.icon;
              return (
                <div key={s.title} className="relative rounded-2xl border border-slate-200 bg-white p-6">
                  <span className="absolute right-5 top-5 font-serif text-3xl text-slate-200">
                    {String(i + 1).padStart(2, "0")}
                  </span>
                  <span className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600 ring-1 ring-brand-100">
                    <Icon size={20} />
                  </span>
                  <h3 className="mt-4 font-serif text-lg font-semibold text-ink-900">{s.title}</h3>
                  <p className="mt-2 text-sm text-slate-500">{s.body}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="container-page py-20">
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <div>
            <h2 className="font-serif text-3xl font-semibold text-ink-900">
              More than answers — a path to resolution
            </h2>
            <p className="mt-4 text-slate-500">
              Every explanation cites the law it rests on. When you're ready to act, we hand you the
              right official portal and a checklist of what to prepare.
            </p>
            <ul className="mt-8 space-y-5">
              <li className="flex gap-4">
                <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
                  <Building2 size={18} />
                </span>
                <div>
                  <p className="font-medium text-ink-900">Government portal guidance</p>
                  <p className="text-sm text-slate-500">RTI Online, National Consumer Helpline, SHe-Box, e-Daakhil and more.</p>
                </div>
              </li>
              <li className="flex gap-4">
                <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                  <FileText size={18} />
                </span>
                <div>
                  <p className="font-medium text-ink-900">Document modernizer</p>
                  <p className="text-sm text-slate-500">Upload a dense legal document and read a simplified, side-by-side version.</p>
                </div>
              </li>
              <li className="flex gap-4">
                <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brass-50 text-brass-600">
                  <BookOpen size={18} />
                </span>
                <div>
                  <p className="font-medium text-ink-900">Saved answers &amp; history</p>
                  <p className="text-sm text-slate-500">Bookmark guidance and revisit past questions whenever you need them.</p>
                </div>
              </li>
            </ul>
          </div>
          <div className="rounded-3xl border border-slate-200 bg-gradient-to-br from-slate-50 to-white p-8 shadow-card">
            <div className="rounded-2xl border border-slate-200 bg-white p-5">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-400">You ask</p>
              <p className="mt-1 text-sm text-ink-800">
                "My landlord won't return my security deposit after I moved out. What can I do?"
              </p>
            </div>
            <div className="mt-4 rounded-2xl border border-slate-200 bg-white p-5">
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-800">
                  Tenant & Rent
                </span>
                <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800">
                  Medium complexity
                </span>
              </div>
              <p className="mt-3 text-sm text-ink-800">
                Under the Model Tenancy Act, 2021, the deposit must be refunded within one month of
                vacating, after lawful deductions…
              </p>
              <div className="mt-3 border-l-2 border-brass-400 pl-3 text-xs text-slate-500">
                Model Tenancy Act, 2021 · Section 11 · India
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Disclaimer + CTA */}
      <section className="bg-ink-900">
        <div className="container-page py-16">
          <div className="rounded-2xl border border-white/10 bg-white/5 p-6 text-sm text-slate-300">
            <p className="font-semibold text-white">Please note</p>
            <p className="mt-1">{DISCLAIMER_TEXT}</p>
          </div>
          <div className="mt-10 text-center">
            <h2 className="font-serif text-3xl font-semibold text-white">Ready when you are</h2>
            <p className="mt-3 text-slate-300">Create a free account and ask your first question.</p>
            <Button to="/register" size="lg" className="mt-6">
              Create your account <ArrowRight size={18} />
            </Button>
          </div>
        </div>
      </section>
    </div>
  );
}
