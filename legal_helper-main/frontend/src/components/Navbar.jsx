import { Link } from "react-router-dom";
import Logo from "./Logo.jsx";
import Button from "./ui/Button.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function Navbar() {
  const { isAuthenticated } = useAuth();
  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/80 backdrop-blur">
      <nav className="container-page flex h-16 items-center justify-between">
        <Logo />
        <div className="flex items-center gap-2 sm:gap-3">
          <Link
            to="/faq"
            className="hidden rounded-lg px-3 py-2 text-sm font-medium text-ink-700 hover:bg-slate-100 sm:block"
          >
            Help & FAQ
          </Link>
          {isAuthenticated ? (
            <Button to="/dashboard" size="sm">
              Go to dashboard
            </Button>
          ) : (
            <>
              <Button to="/login" variant="ghost" size="sm">
                Log in
              </Button>
              <Button to="/register" size="sm">
                Get started
              </Button>
            </>
          )}
        </div>
      </nav>
    </header>
  );
}
