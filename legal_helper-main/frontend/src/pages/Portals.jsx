import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink, ListChecks, FileText, Building2, Search } from "lucide-react";
import { portalService } from "../services/portalService";
import { DOMAINS, DOMAIN_MAP } from "../utils/constants";
import Card from "../components/ui/Card.jsx";
import DomainBadge from "../components/DomainBadge.jsx";
import EmptyState from "../components/ui/EmptyState.jsx";
import Spinner from "../components/ui/Spinner.jsx";

function PortalCard({ portal }) {
  const d = DOMAIN_MAP[portal.domain];
  return (
    <Card className="flex flex-col p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className={`inline-flex h-10 w-10 items-center justify-center rounded-xl ring-1 ${d?.chip || "bg-slate-100 text-slate-600 ring-slate-200"}`}>
            {d ? <d.icon size={18} /> : <Building2 size={18} />}
          </span>
          <div>
            <h3 className="font-serif text-lg font-semibold text-ink-900">{portal.name}</h3>
            <DomainBadge domain={portal.domain} />
          </div>
        </div>
      </div>

      {portal.description && (
        <p className="mt-3 text-sm leading-relaxed text-slate-600">{portal.description}</p>
      )}

      {portal.steps?.length > 0 && (
        <div className="mt-4">
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">
            <ListChecks size={13} /> How to file
          </p>
          <ol className="mt-2 space-y-1.5">
            {portal.steps.map((s, i) => (
              <li key={i} className="flex gap-2 text-sm text-slate-600">
                <span className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-slate-100 text-xs font-semibold text-ink-700">
                  {i + 1}
                </span>
                {s}
              </li>
            ))}
          </ol>
        </div>
      )}

      {portal.required_documents?.length > 0 && (
        <div className="mt-4">
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">
            <FileText size={13} /> Documents you'll need
          </p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {portal.required_documents.map((doc, i) => (
              <span key={i} className="rounded-lg bg-slate-100 px-2 py-1 text-xs text-ink-700">
                {doc}
              </span>
            ))}
          </div>
        </div>
      )}

      {portal.url && (
        <a
          href={portal.url}
          target="_blank"
          rel="noreferrer"
          className="mt-5 inline-flex items-center justify-center gap-1.5 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-medium text-white shadow-soft transition-colors hover:bg-brand-700"
        >
          Visit official portal <ExternalLink size={15} />
        </a>
      )}
    </Card>
  );
}

export default function Portals() {
  const [active, setActive] = useState("all");

  const { data: portals = [], isLoading } = useQuery({
    queryKey: ["portals", active],
    queryFn: () => portalService.list(active === "all" ? undefined : active),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-3xl font-semibold text-ink-900">Government portals</h1>
        <p className="mt-1 text-slate-500">
          Official portals for filing complaints and requests, with the steps and documents for each.
        </p>
      </div>

      {/* Domain filter */}
      <div className="flex flex-wrap gap-2">
        <button
          onClick={() => setActive("all")}
          className={`rounded-full px-4 py-1.5 text-sm font-medium transition-colors ${
            active === "all" ? "bg-ink-900 text-white" : "bg-white text-ink-700 ring-1 ring-slate-200 hover:bg-slate-50"
          }`}
        >
          All portals
        </button>
        {DOMAINS.map((d) => (
          <button
            key={d.key}
            onClick={() => setActive(d.key)}
            className={`inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-sm font-medium transition-colors ${
              active === d.key ? "bg-ink-900 text-white" : "bg-white text-ink-700 ring-1 ring-slate-200 hover:bg-slate-50"
            }`}
          >
            <d.icon size={14} /> {d.short}
          </button>
        ))}
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16">
          <Spinner size={28} />
        </div>
      ) : portals.length === 0 ? (
        <EmptyState
          icon={Search}
          title="No portals found"
          description="There are no portals listed for this category yet."
        />
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {portals.map((p) => (
            <PortalCard key={p.id} portal={p} />
          ))}
        </div>
      )}
    </div>
  );
}
