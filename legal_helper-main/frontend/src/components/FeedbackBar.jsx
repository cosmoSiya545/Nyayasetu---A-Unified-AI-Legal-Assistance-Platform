import { useState } from "react";
import { ThumbsUp, ThumbsDown, Flag, Check } from "lucide-react";
import { feedbackService } from "../services/feedbackService";
import { errorMessage } from "../services/api";
import { useToast } from "../context/ToastContext.jsx";

export default function FeedbackBar({ messageId }) {
  const toast = useToast();
  const [submitted, setSubmitted] = useState(false);
  const [reporting, setReporting] = useState(false);
  const [comment, setComment] = useState("");

  async function send(payload) {
    try {
      await feedbackService.submit({ message_id: messageId, ...payload });
      setSubmitted(true);
      setReporting(false);
      toast.success("Thanks for your feedback.");
    } catch (e) {
      toast.error(errorMessage(e));
    }
  }

  if (submitted) {
    return (
      <div className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-700">
        <Check size={14} /> Feedback recorded
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs text-slate-500">Was this helpful?</span>
        <button
          onClick={() => send({ is_helpful: true })}
          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-ink-700 hover:border-emerald-300 hover:bg-emerald-50"
        >
          <ThumbsUp size={13} /> Helpful
        </button>
        <button
          onClick={() => send({ is_helpful: false })}
          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-ink-700 hover:border-rose-300 hover:bg-rose-50"
        >
          <ThumbsDown size={13} /> Not helpful
        </button>
        <button
          onClick={() => setReporting((v) => !v)}
          className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-medium text-slate-500 hover:text-rose-600"
        >
          <Flag size={13} /> Report incorrect info
        </button>
      </div>
      {reporting && (
        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder="Tell us what looks incorrect (optional)"
            className="h-9 flex-1 rounded-lg border border-slate-300 px-3 text-sm focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500"
          />
          <button
            onClick={() => send({ incorrect_information_flag: true, is_helpful: false, comment })}
            className="h-9 rounded-lg bg-rose-600 px-3 text-xs font-semibold text-white hover:bg-rose-700"
          >
            Submit report
          </button>
        </div>
      )}
    </div>
  );
}
