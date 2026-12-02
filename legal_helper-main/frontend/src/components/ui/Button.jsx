import { Link } from "react-router-dom";
import Spinner from "./Spinner.jsx";

const VARIANTS = {
  primary: "bg-brand-600 text-white hover:bg-brand-700 focus-visible:ring-brand-500 shadow-soft",
  secondary: "bg-ink-900 text-white hover:bg-ink-700 focus-visible:ring-ink-600",
  outline: "border border-slate-300 bg-white text-ink-800 hover:bg-slate-50 focus-visible:ring-brand-500",
  ghost: "text-ink-700 hover:bg-slate-100 focus-visible:ring-brand-500",
  danger: "bg-rose-600 text-white hover:bg-rose-700 focus-visible:ring-rose-500",
  brass: "bg-brass-500 text-white hover:bg-brass-600 focus-visible:ring-brass-500 shadow-soft",
};

const SIZES = {
  sm: "h-9 px-3 text-sm gap-1.5",
  md: "h-11 px-5 text-sm gap-2",
  lg: "h-12 px-6 text-base gap-2",
};

export default function Button({
  variant = "primary",
  size = "md",
  loading = false,
  disabled = false,
  className = "",
  to,
  children,
  ...props
}) {
  const classes = `inline-flex items-center justify-center rounded-xl font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${VARIANTS[variant]} ${SIZES[size]} ${className}`;

  if (to) {
    return (
      <Link to={to} className={classes} {...props}>
        {children}
      </Link>
    );
  }

  return (
    <button className={classes} disabled={disabled || loading} {...props}>
      {loading && <Spinner size={16} />}
      {children}
    </button>
  );
}
