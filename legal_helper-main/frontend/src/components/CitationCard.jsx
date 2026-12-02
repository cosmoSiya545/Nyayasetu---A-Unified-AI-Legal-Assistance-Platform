import { BookOpen, ExternalLink, MapPin } from "lucide-react";

export default function CitationCard({ citation }) {
  return (
    <div className="rounded-xl border border-slate-200 border-l-4 border-l-brass-500 bg-white p-4 shadow-soft">
      <div className="flex items-start gap-2">
        <BookOpen size={16} className="mt-0.5 shrink-0 text-brass-600" />
        <div className="min-w-0 flex-1">
          <p className="font-sans text-sm font-semibold text-ink-900">{citation.statute_name}</p>
          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500">
            {citation.section && <span className="font-medium text-ink-700">{citation.section}</span>}
            {citation.jurisdiction && (
              <span className="inline-flex items-center gap-1">
                <MapPin size={12} /> {citation.jurisdiction}
              </span>
            )}
          </div>
          {citation.snippet && <p className="mt-2 text-sm leading-relaxed text-slate-600">{citation.snippet}</p>}
          {citation.source_url && (
            <a
              href={citation.source_url}
              target="_blank"
              rel="noreferrer"
              className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-700"
            >
              View source <ExternalLink size={12} />
            </a>
          )}
        </div>
      </div>
    </div>
  );
}
