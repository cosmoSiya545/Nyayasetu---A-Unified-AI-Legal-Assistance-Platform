import { useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { Mail, KeyRound, Lock, ArrowRight, Info, CheckCircle2 } from "lucide-react";
import AuthShell from "../components/AuthShell.jsx";
import Input from "../components/ui/Input.jsx";
import Button from "../components/ui/Button.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../context/ToastContext.jsx";
import { errorMessage } from "../services/api";
import { isEmail, passwordIssues } from "../utils/validators";
import { authService } from "../services/authService";

export default function ForgotPassword() {
  const { isAuthenticated } = useAuth();
  const toast = useToast();

  const [step, setStep] = useState(1); // 1 = request, 2 = reset, 3 = done
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);

  if (isAuthenticated) return <Navigate to="/dashboard" replace />;

  async function requestReset(ev) {
    ev.preventDefault();
    if (!isEmail(email)) {
      setErrors({ email: "Enter a valid email address." });
      return;
    }
    setErrors({});
    setLoading(true);
    try {
      await authService.forgotPassword({ email });
      toast.success("If that email is registered, reset instructions have been sent.");
      setStep(2);
    } catch (err) {
      toast.error(errorMessage(err, "Could not start password reset."));
    } finally {
      setLoading(false);
    }
  }

  async function submitReset(ev) {
    ev.preventDefault();
    const e = {};
    if (!token.trim()) e.token = "Paste the reset token you received.";
    const pw = passwordIssues(password);
    if (pw.length) e.password = pw[0];
    if (confirm !== password) e.confirm = "Passwords do not match.";
    setErrors(e);
    if (Object.keys(e).length) return;

    setLoading(true);
    try {
      await authService.resetPassword({ email, token: token.trim(), new_password: password });
      toast.success("Password updated. You can log in now.");
      setStep(3);
    } catch (err) {
      toast.error(errorMessage(err, "Reset failed. The token may be invalid or expired."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell
      title="Reset your password"
      subtitle={
        step === 1
          ? "Enter your email and we'll send reset instructions."
          : step === 2
          ? "Enter the reset token and choose a new password."
          : "Your password has been reset."
      }
    >
      {step === 1 && (
        <form onSubmit={requestReset} className="space-y-4" noValidate>
          <Input
            label="Email"
            type="email"
            icon={Mail}
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={errors.email}
            autoComplete="email"
          />
          <Button type="submit" loading={loading} className="w-full" size="lg">
            Send reset link <ArrowRight size={18} />
          </Button>
        </form>
      )}

      {step === 2 && (
        <form onSubmit={submitReset} className="space-y-4" noValidate>
          <div className="flex gap-2 rounded-xl border border-brand-100 bg-brand-50 p-3 text-xs text-brand-800">
            <Info size={16} className="mt-0.5 shrink-0" />
            <div>
              <p className="font-semibold">Reset token</p>
              <p className="mt-0.5">
                This installation does not send email yet. The reset token for your account is shown in
                the terminal where the backend server is running (look for "[password-reset]"). Copy it
                and paste it below.
              </p>
            </div>
          </div>
          <Input
            label="Reset token"
            icon={KeyRound}
            placeholder="Paste your reset token"
            value={token}
            onChange={(e) => setToken(e.target.value)}
            error={errors.token}
          />
          <Input
            label="New password"
            type="password"
            icon={Lock}
            placeholder="Create a strong password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={errors.password}
            autoComplete="new-password"
          />
          <Input
            label="Confirm new password"
            type="password"
            icon={Lock}
            placeholder="Re-enter your password"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            error={errors.confirm}
            autoComplete="new-password"
          />
          <Button type="submit" loading={loading} className="w-full" size="lg">
            Update password
          </Button>
        </form>
      )}

      {step === 3 && (
        <div className="rounded-2xl border border-emerald-100 bg-emerald-50 p-6 text-center">
          <CheckCircle2 className="mx-auto text-emerald-600" size={36} />
          <p className="mt-3 text-sm text-emerald-800">
            Your password has been updated successfully.
          </p>
          <Button to="/login" className="mt-4" size="lg">
            Continue to log in
          </Button>
        </div>
      )}

      {step !== 3 && (
        <p className="mt-6 text-center text-sm text-slate-500">
          Remembered it?{" "}
          <Link to="/login" className="font-semibold text-brand-600 hover:text-brand-700">
            Back to log in
          </Link>
        </p>
      )}
    </AuthShell>
  );
}
