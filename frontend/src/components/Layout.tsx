import { Suspense } from "react";
import { Link, NavLink, Outlet, useMatch } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { SavedJobsProvider } from "../context/SavedJobsContext";
import { ProfileDropdown } from "./ProfileDropdown";
import { EditorSkeleton, PageSkeleton } from "./Skeleton";

const navItems = [
  { to: "/jobs", label: "Jobs" },
  { to: "/analyze", label: "Analyze" },
  { to: "/saved", label: "Saved" },
  { to: "/history", label: "History" },
  { to: "/documents", label: "Documents" },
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
    <div className={`bg-gray-50 text-gray-900 ${fullScreen ? "flex h-dvh flex-col" : "min-h-screen"}`}>
      <header className="shrink-0 border-b border-gray-200 bg-white">
        <div className={`mx-auto flex items-center gap-6 px-4 py-3 ${fullScreen ? "" : "max-w-5xl"}`}>
          <Link to="/upload" className="text-xl font-bold tracking-tight">
            JobFit
          </Link>
          <nav className="flex flex-1 flex-wrap gap-x-4 gap-y-2 text-sm">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  isActive
                    ? "font-semibold text-gray-900"
                    : "text-gray-500 hover:text-gray-900 motion-safe:transition-colors motion-safe:duration-150 motion-safe:ease-in-out"
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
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
      </header>
      <main className={fullScreen ? "min-h-0 flex-1 overflow-y-auto lg:overflow-hidden" : "mx-auto max-w-5xl px-4 py-8"}>
        <SavedJobsProvider key={authUser?.id}>
          {/* Pages load on demand; suspending here keeps the header on screen. */}
          <Suspense fallback={fullScreen
            ? <EditorSkeleton label="Loading page…" />
            : <PageSkeleton label="Loading page…" />}>
            <Outlet />
          </Suspense>
        </SavedJobsProvider>
      </main>
    </div>
  );
}
