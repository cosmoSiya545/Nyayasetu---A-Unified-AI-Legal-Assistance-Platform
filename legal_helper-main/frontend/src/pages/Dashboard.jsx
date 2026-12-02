import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Send, MessageSquareText, Clock, Building2, FileText } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import { conversationService } from "../services/conversationService";
import { DOMAINS } from "../utils/constants";
import { formatDateTime, domainLabel } from "../utils/format";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import Card from "../components/ui/Card.jsx";
import DomainBadge from "../components/DomainBadge.jsx";

const SUGGESTIONS = {
  tenant: "My landlord is refusing to return my security deposit. What are my rights?",
  consumer: "I received a defective product and the seller won't refund me. What can I do?",
  harassment: "I'm facing harassment at my workplace. How do I file a complaint under the POSH Act?",
  rti: "How do I file an RTI request and how long does the department have to respond?",
};

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");

  const { data: conversations = [], isLoading } = useQuery({
    queryKey: ["conversations"],
    queryFn: conversationService.list,
  });

  function ask(text) {
    const q = (text ?? query).trim();
    if (!q) return;
    navigate("/chat", { state: { initialQuery: q } });
  }

  const recent = conversations.slice(0, 5);
  const firstName = user?.name?.split(" ")[0] || "there";

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-serif text-3xl font-semibold text-ink-900">
          Hello, {firstName}
        </h1>
        <p className="mt-1 text-slate-500">What legal question can we help you with today?</p>
      </div>

      {/* Ask box */}
      <Card className="p-5">
        <label htmlFor="ask" className="field-label">
          Describe your situation
        </label>
        <div className="mt-2 flex flex-col gap-3 sm:flex-row">
          <textarea
            id="ask"
            rows={2}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) ask();
            }}
            placeholder="e.g. My landlord won't return my deposit after I moved out…"
            className="scroll-slim w-full resize-none rounded-xl border border-slate-300 px-4 py-3 text-sm text-ink-800 focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500"
          />
          <button
            onClick={() => ask()}
            disabled={!query.trim()}
            className="inline-flex h-12 shrink-0 items-center justify-center gap-2 rounded-xl bg-brand-600 px-5 text-sm font-medium text-white shadow-soft transition-colors hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-60 sm:h-auto"
          >
            <Send size={16} /> Ask
          </button>
        </div>
        <p className="mt-2 text-xs text-slate-400">Press Ctrl/⌘ + Enter to send.</p>
      </Card>

      {/* Domain quick starts */}
      <div>
        <h2 className="font-serif text-lg font-semibold text-ink-900">Start with a topic</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {DOMAINS.map((d) => {
            const Icon = d.icon;
            return (
              <button
                key={d.key}
                onClick={() => ask(SUGGESTIONS[d.key])}
                className="card group p-5 text-left transition-shadow hover:shadow-card"
              >
                <span className={`inline-flex h-10 w-10 items-center justify-center rounded-xl ring-1 ${d.chip}`}>
                  <Icon size={18} />
                </span>
                <h3 className="mt-3 font-medium text-ink-900">{d.label}</h3>
                <p className="mt-1 line-clamp-2 text-xs text-slate-500">{d.blurb}</p>
                <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-brand-600 opacity-0 transition-opacity group-hover:opacity-100">
                  Ask about this <ArrowRight size={12} />
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Recent + shortcuts */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className="font-serif text-lg font-semibold text-ink-900">Recent conversations</h2>
            <Link to="/history" className="text-sm font-medium text-brand-600 hover:text-brand-700">
              View all
            </Link>
          </div>
          <div className="mt-4 space-y-3">
            {isLoading && <p className="text-sm text-slate-400">Loading…</p>}
            {!isLoading && recent.length === 0 && (
              <Card className="p-6 text-center text-sm text-slate-500">
                <MessageSquareText className="mx-auto mb-2 text-slate-300" size={28} />
                No conversations yet. Ask your first question above.
              </Card>
            )}
            {recent.map((c) => (
              <Link
                key={c.id}
                to={`/chat/${c.id}`}
                className="card flex items-center justify-between gap-4 p-4 transition-shadow hover:shadow-card"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    {c.domain && <DomainBadge domain={c.domain} />}
                    <p className="truncate font-medium text-ink-900">{c.title}</p>
                  </div>
                  {c.last_message && (
                    <p className="mt-1 truncate text-sm text-slate-500">{c.last_message}</p>
                  )}
                </div>
                <div className="flex shrink-0 items-center gap-1 text-xs text-slate-400">
                  <Clock size={12} /> {formatDateTime(c.updated_at)}
                </div>
              </Link>
            ))}
          </div>
        </div>

        <div className="space-y-3">
          <h2 className="font-serif text-lg font-semibold text-ink-900">Tools</h2>
          <Link to="/portals" className="card flex items-center gap-3 p-4 transition-shadow hover:shadow-card">
            <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
              <Building2 size={18} />
            </span>
            <div>
              <p className="font-medium text-ink-900">Government portals</p>
              <p className="text-xs text-slate-500">Find the right official portal</p>
            </div>
          </Link>
          <Link to="/documents" className="card flex items-center gap-3 p-4 transition-shadow hover:shadow-card">
            <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
              <FileText size={18} />
            </span>
            <div>
              <p className="font-medium text-ink-900">Document modernizer</p>
              <p className="text-xs text-slate-500">Simplify a legal document</p>
            </div>
          </Link>
        </div>
      </div>

      <DisclaimerBanner />
    </div>
  );
}
