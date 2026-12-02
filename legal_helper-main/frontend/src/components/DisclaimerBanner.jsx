import { Scale } from "lucide-react";
import { DISCLAIMER_TEXT } from "../utils/constants";

export default function DisclaimerBanner({ className = "" }) {
  return (
    <div
      className={`flex items-start gap-3 rounded-xl border border-brass-300/60 bg-brass-50 px-4 py-3 text-sm text-ink-700 ${className}`}
    >
      <Scale size={18} className="mt-0.5 shrink-0 text-brass-600" />
      <p>{DISCLAIMER_TEXT}</p>
    </div>
  );
}
