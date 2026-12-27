import { NavLink, Outlet } from "react-router-dom";
import { useFetch } from "../hooks";
import { windowLabel } from "../lib/format";

export const GITHUB =
  import.meta.env.VITE_GITHUB_URL || "https://github.com";

const links = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/resume", label: "Resume Analysis" },
  { to: "/how-it-works", label: "How it works" },
];

export default function Layout() {
  const { data: summary } = useFetch("/api/market/summary");
  const window = summary
    ? windowLabel(summary.posted_from, summary.posted_to)
    : "";

  return (
    <div className="min-h-screen">
      <header className="border-b border-hair">
        <div className="mx-auto flex h-16 max-w-[1280px] items-center justify-between px-5 sm:px-8">
          <div className="flex items-center gap-5 sm:gap-11">
            <NavLink
              to="/"
              className="flex shrink-0 items-center gap-2.5 font-display text-[26px] leading-none tracking-tight"
            >
              <i className="inline-block h-2.5 w-2.5 bg-accent" />
              CareerScope
            </NavLink>

            <nav className="flex gap-5 text-sm sm:gap-8">
              {links.map((l) => (
                <NavLink
                  key={l.to}
                  to={l.to}
                  end={l.end}
                  className={({ isActive }) =>
                    `whitespace-nowrap border-b-2 py-5 font-medium ${
                      isActive
                        ? "border-accent font-semibold text-ink"
                        : "border-transparent text-muted hover:text-ink"
                    }`
                  }
                >
                  {l.label}
                </NavLink>
              ))}
            </nav>
          </div>

          <a
            href={GITHUB}
            target="_blank"
            rel="noopener noreferrer"
            className="hidden border border-hair bg-white px-3 py-1.5 font-mono text-xs sm:block"
          >
            GitHub ↗
          </a>
        </div>
      </header>

      <main className="mx-auto max-w-[1280px] px-5 pb-6 pt-9 sm:px-8">
        <Outlet context={{ summary }} />
      </main>

      <footer className="mx-auto flex max-w-[1280px] flex-wrap justify-between gap-2 border-t border-hair px-5 py-5 text-xs text-muted sm:px-8">
        <span>
          Data: Kaggle job postings dataset
          {window && ` · posted ${window}`} · a snapshot, not live
        </span>

        <span>
          <NavLink to="/how-it-works" className="hover:text-ink">
            How it works
          </NavLink>
          {" · "}
          <a
            href={GITHUB}
            target="_blank"
            rel="noopener noreferrer"
            className="hover:text-ink"
          >
            GitHub
          </a>
        </span>
      </footer>
    </div>
  );
}
