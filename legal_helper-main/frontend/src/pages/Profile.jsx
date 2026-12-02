import { useState } from "react";
import { User, Mail, Shield, Calendar, Lock, Save } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../context/ToastContext.jsx";
import { authService } from "../services/authService";
import { errorMessage } from "../services/api";
import { passwordIssues } from "../utils/validators";
import { formatDate } from "../utils/format";
import Card from "../components/ui/Card.jsx";
import Input from "../components/ui/Input.jsx";
import Button from "../components/ui/Button.jsx";

export default function Profile() {
  const { user, setUser } = useAuth();
  const toast = useToast();

  const [name, setName] = useState(user?.name || "");
  const [savingName, setSavingName] = useState(false);

  const [pw, setPw] = useState({ current_password: "", new_password: "", confirm: "" });
  const [pwErrors, setPwErrors] = useState({});
  const [savingPw, setSavingPw] = useState(false);

  async function saveName(e) {
    e.preventDefault();
    if (name.trim().length < 2) {
      toast.error("Please enter your full name.");
      return;
    }
    setSavingName(true);
    try {
      const updated = await authService.updateProfile({ name: name.trim() });
      setUser(updated);
      toast.success("Profile updated.");
    } catch (err) {
      toast.error(errorMessage(err, "Could not update your profile."));
    } finally {
      setSavingName(false);
    }
  }

  async function savePassword(e) {
    e.preventDefault();
    const errs = {};
    if (!pw.current_password) errs.current_password = "Enter your current password.";
    const issues = passwordIssues(pw.new_password);
    if (issues.length) errs.new_password = issues[0];
    if (pw.confirm !== pw.new_password) errs.confirm = "Passwords do not match.";
    setPwErrors(errs);
    if (Object.keys(errs).length) return;

    setSavingPw(true);
    try {
      await authService.changePassword({
        current_password: pw.current_password,
        new_password: pw.new_password,
      });
      toast.success("Password changed.");
      setPw({ current_password: "", new_password: "", confirm: "" });
    } catch (err) {
      toast.error(errorMessage(err, "Could not change your password."));
    } finally {
      setSavingPw(false);
    }
  }

  const infoRows = [
    { icon: Mail, label: "Email", value: user?.email },
    { icon: Shield, label: "Role", value: user?.role === "ADMIN" ? "Administrator" : "Member" },
    { icon: Calendar, label: "Joined", value: user?.created_at ? formatDate(user.created_at) : "—" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-3xl font-semibold text-ink-900">Profile &amp; settings</h1>
        <p className="mt-1 text-slate-500">Manage your account details and password.</p>
      </div>

      {/* Identity header */}
      <Card className="flex items-center gap-4 p-5">
        <span className="inline-flex h-16 w-16 items-center justify-center rounded-2xl bg-ink-900 font-serif text-2xl text-brass-400">
          {user?.name?.charAt(0)?.toUpperCase() || "?"}
        </span>
        <div>
          <p className="font-serif text-xl font-semibold text-ink-900">{user?.name}</p>
          <p className="text-sm text-slate-500">{user?.email}</p>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Edit profile */}
        <Card className="p-5">
          <h2 className="font-serif text-lg font-semibold text-ink-900">Personal details</h2>
          <form onSubmit={saveName} className="mt-4 space-y-4">
            <Input
              label="Full name"
              icon={User}
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
            <Button type="submit" loading={savingName}>
              <Save size={16} /> Save changes
            </Button>
          </form>

          <div className="mt-6 border-t border-slate-100 pt-4">
            <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-slate-400">
              Account information
            </p>
            <dl className="space-y-2.5">
              {infoRows.map((row) => (
                <div key={row.label} className="flex items-center gap-3 text-sm">
                  <row.icon size={15} className="text-slate-400" />
                  <dt className="w-16 text-slate-500">{row.label}</dt>
                  <dd className="font-medium text-ink-800">{row.value}</dd>
                </div>
              ))}
            </dl>
          </div>
        </Card>

        {/* Change password */}
        <Card className="p-5">
          <h2 className="font-serif text-lg font-semibold text-ink-900">Change password</h2>
          <form onSubmit={savePassword} className="mt-4 space-y-4" noValidate>
            <Input
              label="Current password"
              type="password"
              icon={Lock}
              value={pw.current_password}
              onChange={(e) => setPw({ ...pw, current_password: e.target.value })}
              error={pwErrors.current_password}
              autoComplete="current-password"
            />
            <Input
              label="New password"
              type="password"
              icon={Lock}
              value={pw.new_password}
              onChange={(e) => setPw({ ...pw, new_password: e.target.value })}
              error={pwErrors.new_password}
              hint="At least 8 characters, with a letter and a number."
              autoComplete="new-password"
            />
            <Input
              label="Confirm new password"
              type="password"
              icon={Lock}
              value={pw.confirm}
              onChange={(e) => setPw({ ...pw, confirm: e.target.value })}
              error={pwErrors.confirm}
              autoComplete="new-password"
            />
            <Button type="submit" loading={savingPw}>
              Update password
            </Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
