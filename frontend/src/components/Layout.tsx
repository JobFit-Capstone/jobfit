import { Link, NavLink, Outlet, useMatch } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { SavedJobsProvider } from "../context/SavedJobsContext";
import { ProfileDropdown } from "./ProfileDropdown";

const navItems = [
  { to: "/jobs", label: "Jobs" },
  { to: "/analyze", label: "Analyze" },
  { to: "/saved", label: "Saved" },
  { to: "/history", label: "History" },
  { to: "/documents", label: "Documents" },
];

export default function Layout() {
  const { session, signOut } = useAuth();
  // The resume editor shows a page preview beside a chat, so it uses the full width.
  const wide = useMatch("/documents/:id/edit") !== null;
  const authUser = session?.user;
  const name =
    (typeof authUser?.user_metadata?.full_name === "string" &&
      authUser.user_metadata.full_name) ||
    (typeof authUser?.user_metadata?.name === "string" &&
      authUser.user_metadata.name) ||
    authUser?.email?.split("@")[0] ||
    "Account";
  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <header className="border-b border-gray-200 bg-white">
        <div className={`mx-auto flex items-center gap-6 px-4 py-3 ${wide ? "max-w-[1440px]" : "max-w-5xl"}`}>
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
                    : "text-gray-500 hover:text-gray-900"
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
      <main className={wide ? "mx-auto max-w-[1440px] px-4 py-4" : "mx-auto max-w-5xl px-4 py-8"}>
        <SavedJobsProvider key={authUser?.id}>
          <Outlet />
        </SavedJobsProvider>
      </main>
    </div>
  );
}
