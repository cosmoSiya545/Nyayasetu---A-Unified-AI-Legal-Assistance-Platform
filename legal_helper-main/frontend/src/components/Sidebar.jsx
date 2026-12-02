import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  MessagesSquare,
  Landmark,
  FileStack,
  History,
  Bookmark,
  HelpCircle,
  User,
  Gauge,
  BookText,
  ShieldCheck,
} from "lucide-react";
import Logo from "./Logo.jsx";
import { useAuth } from "../context/AuthContext.jsx";

const USER_LINKS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/chat", label: "Ask a question", icon: MessagesSquare },
  { to: "/portals", label: "Government portals", icon: Landmark },
  { to: "/documents", label: "Document modernizer", icon: FileStack },
  { to: "/history", label: "History", icon: History },
  { to: "/bookmarks", label: "Saved answers", icon: Bookmark },
];

const ADMIN_LINKS = [
  { to: "/admin", label: "Admin overview", icon: Gauge, end: true },
  { to: "/admin/legal-information", label: "Legal information", icon: BookText },
  { to: "/admin/portals", label: "Manage portals", icon: Landmark },
];

const BOTTOM_LINKS = [
  { to: "/profile", label: "Profile", icon: User },
  { to: "/faq", label: "Help & FAQ", icon: HelpCircle },
];

function NavItem({ to, label, icon: Icon, end, onNavigate }) {
  return (
    <NavLink
      to={to}
      end={end}
      onClick={onNavigate}
      className={({ isActive }) =>
        `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
          isActive
            ? "bg-brand-600 text-white shadow-soft"
            : "text-slate-300 hover:bg-ink-700/60 hover:text-white"
        }`
      }
    >
      <Icon size={18} className="shrink-0" />
      {label}
    </NavLink>
  );
}

export default function Sidebar({ onNavigate }) {
  const { isAdmin } = useAuth();
  return (
    <div className="flex h-full flex-col bg-ink-900 px-4 py-5">
      <div className="px-1">
        <Logo light />
      </div>

      <nav className="mt-7 flex-1 space-y-1 overflow-y-auto scroll-slim">
        {USER_LINKS.map((l) => (
          <NavItem key={l.to} {...l} onNavigate={onNavigate} />
        ))}

        {isAdmin && (
          <>
            <p className="px-3 pb-1 pt-5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Administration
            </p>
            {ADMIN_LINKS.map((l) => (
              <NavItem key={l.to} {...l} onNavigate={onNavigate} />
            ))}
          </>
        )}
      </nav>

      <div className="space-y-1 border-t border-ink-700/60 pt-3">
        {BOTTOM_LINKS.map((l) => (
          <NavItem key={l.to} {...l} onNavigate={onNavigate} />
        ))}
        {isAdmin && (
          <div className="mt-2 flex items-center gap-2 px-3 py-1 text-[11px] text-brass-300">
            <ShieldCheck size={13} /> Admin access
          </div>
        )}
      </div>
    </div>
  );
}
