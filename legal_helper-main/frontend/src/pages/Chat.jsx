import { useEffect, useMemo, useRef, useState } from "react";
import { useParams, useNavigate, useLocation, Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Send, Plus, Scale, Loader2, Sparkles, PanelLeftClose, PanelLeft } from "lucide-react";
import { conversationService } from "../services/conversationService";
import { errorMessage } from "../services/api";
import { useToast } from "../context/ToastContext.jsx";
import { DOMAINS, DOMAIN_MAP, DISCLAIMER_TEXT } from "../utils/constants";
import { truncate } from "../utils/format";
import AnswerBlock from "../components/AnswerBlock.jsx";
import DomainBadge from "../components/DomainBadge.jsx";

const EXAMPLES = [
  { domain: "tenant", text: "My landlord won't return my security deposit. What can I do?" },
  { domain: "consumer", text: "A product I bought online is defective and the seller refuses a refund." },
  { domain: "harassment", text: "How do I file a workplace harassment complaint under the POSH Act?" },
  { domain: "rti", text: "How do I file an RTI request and what are the timelines?" },
];

function UserBubble({ content }) {
  return (
    <div className="flex justify-end">
      <div className="max-w-[85%] rounded-2xl rounded-br-md bg-brand-600 px-4 py-2.5 text-sm text-white shadow-soft">
        {content}
      </div>
    </div>
  );
}

function ThinkingBubble() {
  return (
    <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-500 shadow-soft">
      <Loader2 size={16} className="animate-spin text-brand-600" />
      Reviewing the relevant law…
    </div>
  );
}

export default function Chat() {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const toast = useToast();
  const qc = useQueryClient();

  const [input, setInput] = useState("");
  const [pending, setPending] = useState(null); // optimistic user message text
  const [railOpen, setRailOpen] = useState(true);
  const generation = useRef(0); // bumped whenever the user leaves a conversation, so a late reply cannot hijack the screen
  const bottomRef = useRef(null);
  const initialSent = useRef(false);

  // Recent conversations (rail)
  const { data: conversations = [] } = useQuery({
    queryKey: ["conversations"],
    queryFn: conversationService.list,
  });

  // Active conversation detail
  const { data: conversation, isLoading: loadingConv } = useQuery({
    queryKey: ["conversation", id],
    queryFn: () => conversationService.get(id),
    enabled: !!id,
  });

  const messages = conversation?.messages || [];
  const domain = conversation?.domain;

  // Create a new conversation (first message)
  const createMut = useMutation({
    mutationFn: ({ content }) => conversationService.create({ content }),
    onSuccess: (conv, vars) => {
      qc.setQueryData(["conversation", String(conv.id)], conv);
      qc.invalidateQueries({ queryKey: ["conversations"] });
      if (vars.gen !== generation.current) return; // user already moved on; the answer is saved in History
      setPending(null);
      navigate(`/chat/${conv.id}`, { replace: true });
    },
    onError: (e, vars) => {
      if (vars.gen !== generation.current) return;
      setPending(null);
      toast.error(errorMessage(e, "Could not send your question."));
    },
  });

  // Follow-up message in an existing conversation
  const messageMut = useMutation({
    mutationFn: ({ content, convId }) => conversationService.sendMessage(convId, content),
    onSuccess: (newMessages, vars) => {
      qc.setQueryData(["conversation", String(vars.convId)], (prev) =>
        prev ? { ...prev, messages: [...(prev.messages || []), ...newMessages] } : prev
      );
      qc.invalidateQueries({ queryKey: ["conversations"] });
      qc.invalidateQueries({ queryKey: ["conversation", String(vars.convId)] });
      if (vars.gen === generation.current) setPending(null);
    },
    onError: (e, vars) => {
      if (vars.gen !== generation.current) return;
      setPending(null);
      const timedOut = e?.code === "ECONNABORTED";
      toast.error(
        timedOut
          ? "This is taking too long. Please try again in a moment."
          : errorMessage(e, "Could not send your message.")
      );
    },
  });

  const busy = createMut.isPending || messageMut.isPending;

  function submit(text) {
    const content = (text ?? input).trim();
    if (!content || busy) return;
    setInput("");
    setPending(content);
    if (id) messageMut.mutate({ content, convId: id, gen: generation.current });
    else createMut.mutate({ content, gen: generation.current });
  }

  // Leaving a conversation (New, or opening another one) must never leave the composer locked.
  const prevId = useRef(id);
  useEffect(() => {
    if (prevId.current === id) return; // first render / React StrictMode re-run: nothing changed
    prevId.current = id;
    generation.current += 1;
    createMut.reset();
    messageMut.reset();
    setPending(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  // Auto-send an initial query passed from the dashboard.
  useEffect(() => {
    const initial = location.state?.initialQuery;
    if (!id && initial && !initialSent.current) {
      initialSent.current = true;
      navigate(location.pathname, { replace: true, state: {} }); // clear state
      submit(initial);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, location.state]);

  // Scroll to newest message.
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, pending, busy]);

  const isEmpty = !id && !pending && !busy;
  const orderedConvos = useMemo(() => conversations, [conversations]);

  return (
    <div className="flex h-[calc(100vh-8rem)] gap-4 lg:h-[calc(100vh-7rem)]">
      {/* Conversation rail */}
      {railOpen && (
        <aside className="hidden w-64 shrink-0 flex-col rounded-2xl border border-slate-200 bg-white lg:flex">
          <div className="flex items-center justify-between border-b border-slate-100 p-3">
            <span className="text-sm font-semibold text-ink-900">Conversations</span>
            <button
              onClick={() => setRailOpen(false)}
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-ink-700"
              title="Hide panel"
            >
              <PanelLeftClose size={16} />
            </button>
          </div>
          <button
            onClick={() => navigate("/chat")}
            className="mx-3 mt-3 inline-flex items-center justify-center gap-2 rounded-xl border border-dashed border-slate-300 py-2 text-sm font-medium text-ink-700 hover:border-brand-400 hover:text-brand-600"
          >
            <Plus size={16} /> New conversation
          </button>
          <div className="scroll-slim mt-2 flex-1 space-y-1 overflow-y-auto p-3">
            {orderedConvos.length === 0 && (
              <p className="px-2 py-4 text-center text-xs text-slate-400">No conversations yet.</p>
            )}
            {orderedConvos.map((c) => (
              <Link
                key={c.id}
                to={`/chat/${c.id}`}
                className={`block rounded-xl px-3 py-2 text-sm transition-colors ${
                  String(c.id) === String(id)
                    ? "bg-brand-50 text-brand-800"
                    : "text-ink-700 hover:bg-slate-50"
                }`}
              >
                <span className="flex items-center gap-1.5">
                  {c.domain && <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${DOMAIN_MAP[c.domain]?.dot || "bg-slate-400"}`} />}
                  <span className="truncate font-medium">{c.title}</span>
                </span>
                {c.last_message && (
                  <span className="mt-0.5 block truncate text-xs text-slate-400">{c.last_message}</span>
                )}
              </Link>
            ))}
          </div>
        </aside>
      )}

      {/* Chat panel */}
      <section className="flex min-w-0 flex-1 flex-col rounded-2xl border border-slate-200 bg-slate-50">
        {/* Header */}
        <div className="flex items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 py-3">
          <div className="flex min-w-0 items-center gap-2">
            {!railOpen && (
              <button
                onClick={() => setRailOpen(true)}
                className="hidden rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-ink-700 lg:block"
                title="Show conversations"
              >
                <PanelLeft size={16} />
              </button>
            )}
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-ink-900 font-serif text-brass-400">
              §
            </span>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-ink-900">
                {conversation?.title || "New conversation"}
              </p>
              <p className="text-xs text-slate-400">Legal information assistant</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {domain && <DomainBadge domain={domain} />}
            <button
              onClick={() => navigate("/chat")}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-ink-700 hover:bg-slate-50"
            >
              <Plus size={13} /> New
            </button>
          </div>
        </div>

        {/* Messages */}
        <div className="scroll-slim flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
          {isEmpty ? (
            <div className="mx-auto flex h-full max-w-2xl flex-col items-center justify-center text-center">
              <span className="inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-ink-900 font-serif text-3xl text-brass-400">
                §
              </span>
              <h2 className="mt-5 font-serif text-2xl font-semibold text-ink-900">
                Ask about your legal situation
              </h2>
              <p className="mt-2 max-w-md text-sm text-slate-500">
                Describe what's happening in plain words. You'll get guidance grounded in the
                relevant Indian law, with the sections that apply.
              </p>
              <div className="mt-8 grid w-full gap-3 sm:grid-cols-2">
                {EXAMPLES.map((ex) => {
                  const d = DOMAIN_MAP[ex.domain];
                  const Icon = d.icon;
                  return (
                    <button
                      key={ex.domain}
                      onClick={() => submit(ex.text)}
                      className="card group flex items-start gap-3 p-4 text-left transition-shadow hover:shadow-card"
                    >
                      <span className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ring-1 ${d.chip}`}>
                        <Icon size={15} />
                      </span>
                      <span className="text-sm text-ink-700">{ex.text}</span>
                    </button>
                  );
                })}
              </div>
              <div className="mt-8 flex items-start gap-2 rounded-xl border border-brass-300/60 bg-brass-50 px-4 py-3 text-left text-xs text-ink-700">
                <Scale size={16} className="mt-0.5 shrink-0 text-brass-600" />
                <p>{DISCLAIMER_TEXT}</p>
              </div>
            </div>
          ) : (
            <div className="mx-auto max-w-3xl space-y-4">
              {loadingConv && id && (
                <div className="flex justify-center py-10 text-slate-400">
                  <Loader2 className="animate-spin" />
                </div>
              )}
              {messages.map((m) =>
                m.role === "USER" ? (
                  <UserBubble key={m.id} content={m.content} />
                ) : (
                  <AnswerBlock key={m.id} message={m} domain={domain} />
                )
              )}
              {pending && <UserBubble content={pending} />}
              {busy && <ThinkingBubble />}
              <div ref={bottomRef} />
            </div>
          )}
        </div>

        {/* Composer */}
        <div className="border-t border-slate-200 bg-white p-3 sm:p-4">
          <div className="mx-auto flex max-w-3xl items-end gap-2">
            <textarea
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  submit();
                }
              }}
              placeholder="Ask a follow-up or a new question…"
              className="scroll-slim max-h-40 min-h-[46px] flex-1 resize-none rounded-xl border border-slate-300 px-4 py-3 text-sm text-ink-800 focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500"
            />
            <button
              onClick={() => submit()}
              disabled={!input.trim() || busy}
              className="inline-flex h-[46px] w-[46px] shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white shadow-soft transition-colors hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-60"
              title="Send"
            >
              {busy ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
            </button>
          </div>
          <p className="mx-auto mt-2 flex max-w-3xl items-center gap-1 text-[11px] text-slate-400">
            <Sparkles size={11} /> Answers are drawn from the official text of the Acts, with
            citations — general information, not legal advice.
          </p>
        </div>
      </section>
    </div>
  );
}
