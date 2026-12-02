import { Home, ShoppingBag, ShieldAlert, FileText } from "lucide-react";

// The four supported legal domains, with visual encoding per domain.
export const DOMAINS = [
  {
    key: "tenant",
    label: "Tenant & Rent (Maharashtra)",
    short: "Tenant",
    blurb: "Maharashtra Rent Control Act, 1999: rent, eviction, licences, agreements and landlord duties.",
    icon: Home,
    chip: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    badge: "bg-emerald-100 text-emerald-800",
    dot: "bg-emerald-500",
  },
  {
    key: "consumer",
    label: "Consumer Protection",
    short: "Consumer",
    blurb: "Consumer Protection Act, 2019: defective goods, refunds, e-commerce, limits and complaints.",
    icon: ShoppingBag,
    chip: "bg-brass-50 text-brass-700 ring-brass-300",
    badge: "bg-brass-100 text-brass-700",
    dot: "bg-brass-500",
  },
  {
    key: "harassment",
    label: "Workplace Harassment (POSH)",
    short: "Harassment",
    blurb: "POSH Act, 2013: Internal Committees, complaints, time limits and penalties.",
    icon: ShieldAlert,
    chip: "bg-rose-50 text-rose-700 ring-rose-200",
    badge: "bg-rose-100 text-rose-800",
    dot: "bg-rose-500",
  },
  {
    key: "rti",
    label: "Right to Information (RTI)",
    short: "RTI",
    blurb: "RTI Act, 2005: filing requests, fees, timelines and appeals.",
    icon: FileText,
    chip: "bg-brand-50 text-brand-700 ring-brand-200",
    badge: "bg-brand-100 text-brand-800",
    dot: "bg-brand-500",
  },
];

export const DOMAIN_MAP = DOMAINS.reduce((acc, d) => {
  acc[d.key] = d;
  return acc;
}, {});

export const COMPLEXITY_STYLES = {
  Low: "bg-emerald-100 text-emerald-800",
  Medium: "bg-amber-100 text-amber-800",
  High: "bg-rose-100 text-rose-800",
};

export const DISCLAIMER_TEXT =
  "This platform provides general informational assistance and does not constitute legal advice. Users should consult a qualified legal professional for advice regarding their specific situation.";

export const TOKEN_KEY = "lip_token";
