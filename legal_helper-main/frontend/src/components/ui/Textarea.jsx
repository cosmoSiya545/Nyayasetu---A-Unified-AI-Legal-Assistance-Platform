import { forwardRef } from "react";

const Textarea = forwardRef(function Textarea(
  { label, error, hint, id, className = "", rows = 4, ...props },
  ref
) {
  const inputId = id || props.name;
  return (
    <div className={className}>
      {label && (
        <label htmlFor={inputId} className="field-label">
          {label}
        </label>
      )}
      <textarea
        id={inputId}
        ref={ref}
        rows={rows}
        className={`w-full rounded-xl border bg-white px-3.5 py-2.5 text-sm text-ink-900 placeholder:text-slate-400 transition-colors focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500 ${
          error ? "border-rose-400" : "border-slate-300"
        }`}
        {...props}
      />
      {error ? (
        <p className="mt-1 text-xs font-medium text-rose-600">{error}</p>
      ) : hint ? (
        <p className="mt-1 text-xs text-slate-500">{hint}</p>
      ) : null}
    </div>
  );
});

export default Textarea;
