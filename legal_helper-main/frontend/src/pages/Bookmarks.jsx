import { Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Trash2, ExternalLink } from "lucide-react";
import { bookmarkService } from "../services/bookmarkService";
import { errorMessage } from "../services/api";
import { useToast } from "../context/ToastContext.jsx";
import { formatDateTime } from "../utils/format";
import AnswerBlock from "../components/AnswerBlock.jsx";
import EmptyState from "../components/ui/EmptyState.jsx";
import Spinner from "../components/ui/Spinner.jsx";
import Button from "../components/ui/Button.jsx";

export default function Bookmarks() {
  const toast = useToast();
  const qc = useQueryClient();

  const { data: bookmarks = [], isLoading } = useQuery({
    queryKey: ["bookmarks"],
    queryFn: bookmarkService.list,
  });

  const removeMut = useMutation({
    mutationFn: (id) => bookmarkService.remove(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["bookmarks"] });
      toast.success("Removed from saved answers.");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-3xl font-semibold text-ink-900">Saved answers</h1>
        <p className="mt-1 text-slate-500">Guidance you've bookmarked for quick reference.</p>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16">
          <Spinner size={28} />
        </div>
      ) : bookmarks.length === 0 ? (
        <EmptyState
          icon={Bookmark}
          title="No saved answers yet"
          description="When you get an answer that's useful, tap Save to keep it here."
          action={<Button to="/chat">Ask a question</Button>}
        />
      ) : (
        <div className="space-y-5">
          {bookmarks.map((b) => (
            <div key={b.id} className="space-y-2">
              <div className="flex items-center justify-between gap-3 px-1">
                <p className="text-xs text-slate-400">Saved {formatDateTime(b.created_at)}</p>
                <div className="flex items-center gap-1">
                  <Link
                    to={`/chat/${b.conversation_id}`}
                    className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-medium text-brand-600 hover:bg-brand-50"
                  >
                    Open conversation <ExternalLink size={12} />
                  </Link>
                  <button
                    onClick={() => removeMut.mutate(b.id)}
                    className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-medium text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                  >
                    <Trash2 size={13} /> Remove
                  </button>
                </div>
              </div>
              <AnswerBlock
                message={{
                  id: b.message_id,
                  content: b.content,
                  complexity: b.complexity,
                  citations: b.citations,
                }}
                domain={b.domain}
                showActions={false}
              />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
