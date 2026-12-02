import Badge from "./ui/Badge.jsx";
import { DOMAIN_MAP } from "../utils/constants";

export default function DomainBadge({ domain }) {
  const d = DOMAIN_MAP[domain];
  if (!d) {
    return <Badge className="bg-slate-100 text-slate-700">General</Badge>;
  }
  return (
    <Badge className={d.badge}>
      <span className={`h-1.5 w-1.5 rounded-full ${d.dot}`} />
      {d.short}
    </Badge>
  );
}
