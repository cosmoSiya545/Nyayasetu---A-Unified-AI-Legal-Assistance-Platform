import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Search, Trash2, MessageSquareText, Clock, ArrowRight } from "lucide-react";
import { conversationService } from "../services/conversationService";
import { errorMessage } from "../services/api";
import { useToast } from "../context/ToastContext.jsx";
import { DOMAINS } from "../utils/constants";
import { formatDateTime } from "../utils/format";
import Card from "../components/ui/Card.jsx";
import DomainBadge from "../components/DomainBadge.jsx";
import EmptyState from "../components/ui/EmptyState.jsx";
import Spinner from "../components/ui/Spinner.jsx";
import Modal from "../components/ui/Modal.jsx";
import Button from "../components/ui/Button.jsx";

export default function History() {
  const toast = useToast();
  const qc = useQueryClient();
  const [term, setTerm] = useState("");
  const [domain, setDomain] = useState("all");
  const [toDelete, setToDelete] = useState(null);

  const { data: conversations = [], isLoading } = useQuery({
    queryKey: ["conversations"],
    queryFn: conversationService.list,
  });

  const deleteMut = useMutation({
    mutationFn: (id) => conversationService.remove(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["conversations"] });
      toast.success("Conversation deleted.");
      setToDelete(null);
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const filtered = conversations.filter((c) => {
    const matchesDomain = domain === "all" || c.domain === domain;
    const matchesTerm =
      !term ||
      c.title?.toLowerCase().includes(term.toLowerCase()) ||
      c.last_message?.toLowerCase().includes(term.toLowerCase());
    return matchesDomain && matchesTerm;
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-3xl font-semibold text-ink-900">History</h1>
        <p className="mt-1 text-slate-500">Every question you've asked, in one place.</p>
      </div>

      {/* Controls */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            value={term}
            onChange={(e) => setTerm(e.target.value)}
            placeholder="Search your conversations…"
            className="h-11 w-full rounded-xl border border-slate-300 pl-9 pr-3 text-sm focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500"
          />
        </div>
        <select
          value={domain}
          onChange={(e) => setDomain(e.target.value)}
          className="h-11 rounded-xl border border-slate-300 px-3 text-sm focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500"
        >
          <option value="all">All topics</option>
          {DOMAINS.map((d) => (
            <option key={d.key} value={d.key}>
              {d.label}
            </option>
          ))}
        </select>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16">
          <Spinner size={28} />
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={MessageSquareText}
          title={conversations.length === 0 ? "No conversations yet" : "No matches"}
          description={
            conversations.length === 0
              ? "Start a conversation to see it here."
              : "Try a different search term or topic filter."
          }
          action={conversations.length === 0 ? <Button to="/chat">Start a conversation</Button> : null}
        />
      ) : (
        <div className="space-y-3">
          {filtered.map((c) => (
            <Card key={c.id} className="flex items-center justify-between gap-4 p-4">
              <Link to={`/chat/${c.id}`} className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  {c.domain && <DomainBadge domain={c.domain} />}
                  <p className="truncate font-medium text-ink-900">{c.title}</p>
                </div>
                {c.last_message && (
                  <p className="mt-1 truncate text-sm text-slate-500">{c.last_message}</p>
                )}
                <p className="mt-1 flex items-center gap-3 text-xs text-slate-400">
                  <span className="inline-flex items-center gap-1">
                    <MessageSquareText size={12} /> {c.message_count} messages
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Clock size={12} /> {formatDateTime(c.updated_at)}
                  </span>
                </p>
              </Link>
              <div className="flex shrink-0 items-center gap-1">
                <Link
                  to={`/chat/${c.id}`}
                  className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 hover:text-brand-600"
                  title="Open"
                >
                  <ArrowRight size={16} />
                </Link>
                <button
                  onClick={() => setToDelete(c)}
                  className="rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                  title="Delete"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal
        open={!!toDelete}
        onClose={() => setToDelete(null)}
        title="Delete conversation?"
        footer={
          <>
            <Button variant="outline" onClick={() => setToDelete(null)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              loading={deleteMut.isPending}
              onClick={() => deleteMut.mutate(toDelete.id)}
            >
              Delete
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">
          "{toDelete?.title}" and all its messages will be permanently removed. This can't be undone.
        </p>
      </Modal>
    </div>
  );
}
