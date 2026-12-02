import { useQuery } from "@tanstack/react-query";
import {
  Users,
  MessagesSquare,
  HelpCircle,
  FileText,
  ThumbsUp,
  ThumbsDown,
  Flag,
  TrendingUp,
} from "lucide-react";
import { adminService } from "../../services/adminService";
import { DOMAIN_MAP } from "../../utils/constants";
import { formatDate } from "../../utils/format";
import Card from "../../components/ui/Card.jsx";
import Spinner from "../../components/ui/Spinner.jsx";
import DomainBadge from "../../components/DomainBadge.jsx";

function Stat({ icon: Icon, label, value, tone }) {
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between">
        <span className={`inline-flex h-10 w-10 items-center justify-center rounded-xl ${tone}`}>
          <Icon size={18} />
        </span>
      </div>
      <p className="mt-3 font-serif text-3xl font-semibold text-ink-900">{value}</p>
      <p className="text-sm text-slate-500">{label}</p>
    </Card>
  );
}

export default function AdminDashboard() {
  const { data: stats, isLoading } = useQuery({
    queryKey: ["admin", "analytics"],
    queryFn: adminService.analytics,
  });

  const { data: users = [] } = useQuery({
    queryKey: ["admin", "users"],
    queryFn: adminService.users,
  });

  if (isLoading || !stats) {
    return (
      <div className="flex justify-center py-20">
        <Spinner size={28} />
      </div>
    );
  }

  const domainEntries = Object.entries(stats.queries_by_domain || {});
  const maxDomain = Math.max(1, ...domainEntries.map(([, v]) => v));

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-serif text-3xl font-semibold text-ink-900">Admin overview</h1>
        <p className="mt-1 text-slate-500">Platform usage and content at a glance.</p>
      </div>

      {/* Primary stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat icon={Users} label="Registered users" value={stats.total_users} tone="bg-brand-50 text-brand-600" />
        <Stat icon={MessagesSquare} label="Conversations" value={stats.total_conversations} tone="bg-emerald-50 text-emerald-600" />
        <Stat icon={HelpCircle} label="Questions asked" value={stats.total_queries} tone="bg-brass-50 text-brass-600" />
        <Stat icon={FileText} label="Documents uploaded" value={stats.total_documents} tone="bg-rose-50 text-rose-600" />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Queries by domain */}
        <Card className="p-5">
          <h2 className="font-serif text-lg font-semibold text-ink-900">Questions by topic</h2>
          {domainEntries.length === 0 ? (
            <p className="mt-4 text-sm text-slate-400">No data yet.</p>
          ) : (
            <div className="mt-4 space-y-3">
              {domainEntries.map(([key, count]) => {
                const d = DOMAIN_MAP[key];
                return (
                  <div key={key}>
                    <div className="mb-1 flex items-center justify-between text-sm">
                      <span className="font-medium text-ink-800">{d?.label || key}</span>
                      <span className="text-slate-500">{count}</span>
                    </div>
                    <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full rounded-full ${d?.dot || "bg-slate-400"}`}
                        style={{ width: `${(count / maxDomain) * 100}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
          {stats.most_used_domain && (
            <p className="mt-4 flex items-center gap-2 text-sm text-slate-500">
              <TrendingUp size={15} className="text-emerald-500" />
              Most active topic:{" "}
              <span className="font-medium text-ink-800">
                {DOMAIN_MAP[stats.most_used_domain]?.label || stats.most_used_domain}
              </span>
            </p>
          )}
        </Card>

        {/* Feedback */}
        <Card className="p-5">
          <h2 className="font-serif text-lg font-semibold text-ink-900">Feedback</h2>
          <div className="mt-4 grid grid-cols-3 gap-3">
            <div className="rounded-xl bg-emerald-50 p-4 text-center">
              <ThumbsUp className="mx-auto text-emerald-600" size={20} />
              <p className="mt-2 font-serif text-2xl font-semibold text-ink-900">{stats.feedback_helpful}</p>
              <p className="text-xs text-slate-500">Helpful</p>
            </div>
            <div className="rounded-xl bg-rose-50 p-4 text-center">
              <ThumbsDown className="mx-auto text-rose-600" size={20} />
              <p className="mt-2 font-serif text-2xl font-semibold text-ink-900">{stats.feedback_not_helpful}</p>
              <p className="text-xs text-slate-500">Not helpful</p>
            </div>
            <div className="rounded-xl bg-amber-50 p-4 text-center">
              <Flag className="mx-auto text-amber-600" size={20} />
              <p className="mt-2 font-serif text-2xl font-semibold text-ink-900">{stats.incorrect_information_flags}</p>
              <p className="text-xs text-slate-500">Flagged</p>
            </div>
          </div>
          <p className="mt-4 text-sm text-slate-500">
            {stats.total_feedback} total responses submitted by users.
          </p>
        </Card>
      </div>

      {/* Users */}
      <Card className="overflow-hidden p-0">
        <div className="border-b border-slate-100 px-5 py-4">
          <h2 className="font-serif text-lg font-semibold text-ink-900">Users</h2>
        </div>
        <div className="scroll-slim overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-400">
              <tr>
                <th className="px-5 py-3 font-medium">Name</th>
                <th className="px-5 py-3 font-medium">Email</th>
                <th className="px-5 py-3 font-medium">Role</th>
                <th className="px-5 py-3 font-medium">Joined</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50">
                  <td className="px-5 py-3 font-medium text-ink-900">{u.name}</td>
                  <td className="px-5 py-3 text-slate-600">{u.email}</td>
                  <td className="px-5 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                        u.role === "ADMIN" ? "bg-brand-100 text-brand-800" : "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {u.role === "ADMIN" ? "Administrator" : "Member"}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-slate-500">{formatDate(u.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
