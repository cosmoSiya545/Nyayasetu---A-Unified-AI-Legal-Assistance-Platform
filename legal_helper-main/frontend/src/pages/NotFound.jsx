import { Link } from "react-router-dom";
import Button from "../components/ui/Button.jsx";
import Logo from "../components/Logo.jsx";

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-50 px-6 text-center">
      <Logo />
      <p className="mt-10 font-serif text-7xl font-semibold text-ink-900">404</p>
      <h1 className="mt-2 font-serif text-2xl text-ink-800">This page could not be found</h1>
      <p className="mt-2 max-w-sm text-sm text-slate-500">
        The page you're looking for doesn't exist or may have moved.
      </p>
      <div className="mt-6 flex gap-3">
        <Button to="/" variant="outline">Home</Button>
        <Button to="/dashboard">Go to dashboard</Button>
      </div>
    </div>
  );
}
