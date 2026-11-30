import { Settings, SquareArrowRightExit, User } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import type { Users } from "../types/types";
import Avatar from "./Avatar";

interface ProfileDropdownProps {
  user: Users;
  onLogout: () => void;
}

const itemClass =
  "flex min-h-11 w-full items-center gap-3 rounded-xl px-3 text-left text-sm font-semibold";

export function ProfileDropdown({ user, onLogout }: ProfileDropdownProps) {
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function closeOnOutsideClick(event: MouseEvent) {
      if (!dropdownRef.current?.contains(event.target as Node))
        setIsOpen(false);
    }

    document.addEventListener("mousedown", closeOnOutsideClick);
    return () => document.removeEventListener("mousedown", closeOnOutsideClick);
  }, []);

  return (
    <div ref={dropdownRef} className="relative">
      <button
        type="button"
        onClick={() => setIsOpen((open) => !open)}
        className={`flex rounded-full ring-offset-2 motion-safe:transition-shadow hover:ring-2 hover:ring-orange-soft ${isOpen ? "ring-2 ring-orange-soft" : ""}`}
        aria-label="Toggle profile menu"
        aria-haspopup="menu"
        aria-expanded={isOpen}
      >
        <Avatar name={user.name} />
      </button>

      {isOpen && (
        <div
          role="menu"
          className="absolute right-0 z-50 mt-2 w-64 rounded-[20px] border border-line bg-white p-2 shadow-[0_24px_48px_rgba(0,36,78,0.14)]"
        >
          <div className="flex items-center gap-3 px-3 pt-2 pb-3">
            <Avatar name={user.name} className="size-10 text-sm" />
            <div className="min-w-0">
              <p className="truncate text-sm font-bold text-navy">{user.name}</p>
              <p className="truncate text-xs text-muted">{user.email}</p>
            </div>
          </div>

          <div className="border-t border-line-soft py-1">
            <Link
              role="menuitem"
              to="/profile"
              onClick={() => setIsOpen(false)}
              className={`${itemClass} text-ink-2 hover:bg-gray-50`}
            >
              <User size={16} aria-hidden="true" />
              Your Profile
            </Link>
            <Link
              role="menuitem"
              to="/settings"
              onClick={() => setIsOpen(false)}
              className={`${itemClass} text-ink-2 hover:bg-gray-50`}
            >
              <Settings size={16} aria-hidden="true" />
              Settings
            </Link>
          </div>

          <div className="border-t border-line-soft pt-1">
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setIsOpen(false);
                onLogout();
              }}
              className={`${itemClass} text-red-700 hover:bg-red-50`}
            >
              <SquareArrowRightExit size={16} aria-hidden="true" />
              Sign out
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
