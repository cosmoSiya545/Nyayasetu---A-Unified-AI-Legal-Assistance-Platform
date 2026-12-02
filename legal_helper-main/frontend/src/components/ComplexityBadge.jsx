import Badge from "./ui/Badge.jsx";
import { COMPLEXITY_STYLES } from "../utils/constants";

export default function ComplexityBadge({ complexity }) {
  if (!complexity) return null;
  return <Badge className={COMPLEXITY_STYLES[complexity] || "bg-slate-100 text-slate-700"}>{complexity}</Badge>;
}
