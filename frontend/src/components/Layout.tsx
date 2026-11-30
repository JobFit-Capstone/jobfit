import { Suspense } from "react";
import { Link, NavLink, Outlet, useMatch } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { SavedJobsProvider } from "../context/SavedJobsContext";
import Logo from "./Logo";
import { container, PageBody } from "./PageHeader";
import { ProfileDropdown } from "./ProfileDropdown";
import SiteFooter from "./SiteFooter";
import { EditorSkeleton, PageSkeleton } from "./Skeleton";
import { button } from "./ui";

const navItems = [
  { to: "/jobs", label: "Jobs" },
  { to: "/analyze", label: "Analyze" },
  { to: "/saved", label: "Saved Jobs" },
  { to: "/documents", label: "Documents" },
  { to: "/history", label: "History" },
];

export default function Layout() {
  const { session, signOut } = useAuth();
  // The resume editor fills the screen below the header, with its chat as a
  // sidebar along the right edge.
  const fullScreen = useMatch("/documents/:id/edit") !== null;
  const authUser = session?.user;
  const name =
    (typeof authUser?.user_metadata?.full_name === "string" &&
      authUser.user_metadata.full_name) ||
    (typeof authUser?.user_metadata?.name === "string" &&
      authUser.user_metadata.name) ||
    authUser?.email?.split("@")[0] ||
    "Account";
  return (
    <div className={`bg-surface text-navy ${fullScreen ? "flex h-dvh flex-col" : "flex min-h-screen flex-col"}`}>
      <header className={`z-30 shrink-0 border-b border-line bg-white ${fullScreen ? "" : "sticky top-0"}`}>
        <div className={`${container} flex flex-wrap items-center gap-x-7 gap-y-1 py-3`}>
          <Link to="/" className="rounded-xl">
            <Logo />
          </Link>
          <nav aria-label="Main" className="order-last -mx-1 flex w-full gap-0.5 overflow-x-auto px-1 md:order-none md:mx-0 md:w-auto md:flex-1 md:flex-wrap md:px-0">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `inline-flex min-h-11 shrink-0 items-center rounded-full px-3.5 text-[15px] whitespace-nowrap motion-safe:transition-colors ${
                    isActive ? "bg-mist font-bold text-navy" : "font-semibold text-ink-2 hover:bg-indigo-50"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2.5">
            <Link to="/upload" className={`${button.primary} hidden sm:inline-flex`}>
              Upload resume
            </Link>
            {authUser && (
              <ProfileDropdown
                user={{
                  id: authUser.id,
                  name,
                  email: authUser.email ?? "",
                }}
                onLogout={() => void signOut()}
              />
            )}
          </div>
        </div>
      </header>
      <main className={fullScreen ? "min-h-0 flex-1 overflow-y-auto lg:overflow-hidden" : "flex-1"}>
        <SavedJobsProvider key={authUser?.id}>
          {/* Pages load on demand; suspending here keeps the header on screen. */}
          <Suspense fallback={fullScreen
            ? <EditorSkeleton label="Loading page…" />
            : <PageBody><PageSkeleton label="Loading page…" /></PageBody>}>
            <Outlet />
          </Suspense>
        </SavedJobsProvider>
      </main>
      {!fullScreen && <SiteFooter />}
    </div>
  );
}
