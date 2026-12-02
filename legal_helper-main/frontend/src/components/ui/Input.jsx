import { forwardRef } from "react";

const Input = forwardRef(function Input(
  { label, error, hint, id, className = "", icon: Icon, ...props },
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
      <div className="relative">
        {Icon && (
          <Icon
            size={18}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
          />
        )}
        <input
          id={inputId}
          ref={ref}
          className={`h-11 w-full rounded-xl border bg-white text-sm text-ink-900 placeholder:text-slate-400 transition-colors focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-0 ${
            Icon ? "pl-10 pr-3" : "px-3.5"
          } ${error ? "border-rose-400" : "border-slate-300"}`}
          {...props}
        />
      </div>
      {error ? (
        <p className="mt-1 text-xs font-medium text-rose-600">{error}</p>
      ) : hint ? (
        <p className="mt-1 text-xs text-slate-500">{hint}</p>
      ) : null}
    </div>
  );
});

export default Input;
