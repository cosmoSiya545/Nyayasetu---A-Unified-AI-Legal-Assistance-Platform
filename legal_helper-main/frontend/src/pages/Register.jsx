import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { User, Mail, Lock, ArrowRight, Check } from "lucide-react";
import AuthShell from "../components/AuthShell.jsx";
import Input from "../components/ui/Input.jsx";
import Button from "../components/ui/Button.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../context/ToastContext.jsx";
import { errorMessage } from "../services/api";
import { isEmail, passwordIssues } from "../utils/validators";

function Rule({ ok, children }) {
  return (
    <li className={`flex items-center gap-2 ${ok ? "text-emerald-600" : "text-slate-400"}`}>
      <Check size={14} className={ok ? "opacity-100" : "opacity-40"} />
      {children}
    </li>
  );
}

export default function Register() {
  const { register, isAuthenticated } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [form, setForm] = useState({ name: "", email: "", password: "", confirm: "" });
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);

  if (isAuthenticated) return <Navigate to="/dashboard" replace />;

  const pwIssues = passwordIssues(form.password);
  const checks = {
    length: form.password.length >= 8,
    upper: /[A-Z]/.test(form.password),
    lower: /[a-z]/.test(form.password),
    number: /\d/.test(form.password),
  };

  function validate() {
    const e = {};
    if (!form.name.trim()) e.name = "Enter your name.";
    if (!isEmail(form.email)) e.email = "Enter a valid email address.";
    if (pwIssues.length) e.password = pwIssues[0];
    if (form.confirm !== form.password) e.confirm = "Passwords do not match.";
    setErrors(e);
    return Object.keys(e).length === 0;
  }

  async function onSubmit(ev) {
    ev.preventDefault();
    if (!validate()) return;
    setLoading(true);
    try {
      await register({ name: form.name.trim(), email: form.email, password: form.password });
      toast.success("Account created. Welcome to NyayaSetu.");
      navigate("/dashboard", { replace: true });
    } catch (err) {
      toast.error(errorMessage(err, "Could not create your account."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell title="Create your account" subtitle="Free access to plain-language legal guidance.">
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        <Input
          label="Full name"
          name="name"
          icon={User}
          placeholder="Aarav Sharma"
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
          error={errors.name}
          autoComplete="name"
        />
        <Input
          label="Email"
          name="email"
          type="email"
          icon={Mail}
          placeholder="you@example.com"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
          error={errors.email}
          autoComplete="email"
        />
        <Input
          label="Password"
          name="password"
          type="password"
          icon={Lock}
          placeholder="Create a strong password"
          value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })}
          error={errors.password}
          autoComplete="new-password"
        />
        {form.password && (
          <ul className="grid grid-cols-2 gap-1 text-xs">
            <Rule ok={checks.length}>At least 8 characters</Rule>
            <Rule ok={checks.upper}>One uppercase letter</Rule>
            <Rule ok={checks.lower}>One lowercase letter</Rule>
            <Rule ok={checks.number}>One number</Rule>
          </ul>
        )}
        <Input
          label="Confirm password"
          name="confirm"
          type="password"
          icon={Lock}
          placeholder="Re-enter your password"
          value={form.confirm}
          onChange={(e) => setForm({ ...form, confirm: e.target.value })}
          error={errors.confirm}
          autoComplete="new-password"
        />
        <Button type="submit" loading={loading} className="w-full" size="lg">
          Create account <ArrowRight size={18} />
        </Button>
      </form>

      <p className="mt-6 text-center text-sm text-slate-500">
        Already registered?{" "}
        <Link to="/login" className="font-semibold text-brand-600 hover:text-brand-700">
          Log in
        </Link>
      </p>
    </AuthShell>
  );
}
