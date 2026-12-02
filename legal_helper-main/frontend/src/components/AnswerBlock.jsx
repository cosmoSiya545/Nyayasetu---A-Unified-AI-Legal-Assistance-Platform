import { useState } from "react";
import Markdown from "react-markdown";
import { Copy, Check, Bookmark } from "lucide-react";
import DomainBadge from "./DomainBadge.jsx";
import ComplexityBadge from "./ComplexityBadge.jsx";
import CitationCard from "./CitationCard.jsx";
import FeedbackBar from "./FeedbackBar.jsx";
import { bookmarkService } from "../services/bookmarkService";
import { errorMessage } from "../services/api";
import { useToast } from "../context/ToastContext.jsx";

const MD_COMPONENTS = {
  a: (props) => <a target="_blank" rel="noreferrer" {...props} />,
};

const isHindi = (t) => {
  const letters = (String(t).match(/\p{L}/gu) || []).length;
  const dev = (String(t).match(/[\u0900-\u097F]/g) || []).length;
  return letters > 0 && dev / letters > 0.4;
};

export default function AnswerBlock({ message, domain, showActions = true }) {
  const toast = useToast();
  const [copied, setCopied] = useState(false);
  const [saved, setSaved] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch (_) {
      toast.error("Could not copy to clipboard.");
    }
  }

  async function save() {
    try {
      await bookmarkService.create(message.id);
      setSaved(true);
      toast.success("Saved to your answers.");
    } catch (e) {
      toast.error(errorMessage(e));
    }
  }

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-soft sm:p-5">
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <DomainBadge domain={message.domain || domain} />
        <ComplexityBadge complexity={message.complexity} />
      </div>

      <div className="md-content">
        <Markdown components={MD_COMPONENTS}>{message.content}</Markdown>
      </div>

      {message.citations?.length > 0 && (
        <div className="mt-4">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
            {isHindi(message.content) ? "स्रोत (आधिकारिक अंग्रेज़ी पाठ)" : "Sources"}
          </p>
          <div className="grid gap-3">
            {message.citations.map((c) => (
              <CitationCard key={c.id} citation={c} />
            ))}
          </div>
        </div>
      )}

      {showActions && (
        <div className="mt-4 flex flex-col gap-3 border-t border-slate-100 pt-3 sm:flex-row sm:items-center sm:justify-between">
          <FeedbackBar messageId={message.id} />
          <div className="flex items-center gap-2">
            <button
              onClick={copy}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-ink-700 hover:bg-slate-50"
            >
              {copied ? <Check size={13} /> : <Copy size={13} />} {copied ? "Copied" : "Copy"}
            </button>
            <button
              onClick={save}
              disabled={saved}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-ink-700 hover:bg-slate-50 disabled:opacity-60"
            >
              <Bookmark size={13} className={saved ? "fill-brass-500 text-brass-500" : ""} />
              {saved ? "Saved" : "Save"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
