import { useState, type ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, LogOut, Menu, X } from "lucide-react";
import { apiRequest, formatIST } from "../../api/client";
import type { NotificationDTO } from "../../api/types";
import { useAuth } from "../../hooks/useAuth";
import { BrandMark } from "../ui/BrandMark";
import { DemoDataBadge, StatusBadge } from "../ui";

export interface NavItem {
  label: string;
  to: string;
  icon: ReactNode;
  end?: boolean;
  phaseBadge?: string; // Unbuilt modules shown honestly as "Coming in Phase N"
}

export function DashboardShell({
  title,
  navItems,
  mobilePrimaryItems,
  children,
}: {
  title: string;
  navItems: NavItem[];
  mobilePrimaryItems: NavItem[];
  children: ReactNode;
}) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);

  const { data: notifData } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => apiRequest<{ unread_count: number; items: NotificationDTO[] }>("/api/v1/notifications"),
    enabled: Boolean(user),
    refetchInterval: 45_000,
  });

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const handleReadAll = async () => {
    await apiRequest("/api/v1/notifications/read-all", { method: "POST" });
    await queryClient.invalidateQueries({ queryKey: ["notifications"] });
  };

  const renderLinks = (onClick?: () => void) =>
    navItems.map((item) =>
      item.phaseBadge ? (
        <div
          key={item.label}
          className="flex items-center justify-between gap-2 px-3 py-2.5 rounded-control text-sm text-muted/80 select-none"
        >
          <span className="inline-flex items-center gap-2.5">
            {item.icon}
            <span>{item.label}</span>
          </span>
          <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-soft-grey text-muted whitespace-nowrap">
            {item.phaseBadge}
          </span>
        </div>
      ) : (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.end}
          onClick={onClick}
          className={({ isActive }) =>
            `flex items-center gap-2.5 px-3 py-2.5 rounded-control text-sm font-medium transition-colors min-h-[44px] ${
              isActive
                ? "bg-deep-teal text-warm-ivory"
                : "text-charcoal hover:bg-soft-grey/70"
            }`
          }
        >
          {item.icon}
          <span>{item.label}</span>
        </NavLink>
      )
    );

  return (
    <div className="min-h-screen bg-warm-ivory flex">
      {/* Desktop Left Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-64 bg-white border-r border-soft-grey shrink-0 sticky top-0 h-screen">
        <div className="h-16 px-5 flex items-center border-b border-soft-grey">
          <BrandMark />
        </div>
        <nav className="flex-1 overflow-y-auto p-3 space-y-1" aria-label="Dashboard navigation">
          {renderLinks()}
        </nav>
        <div className="p-4 border-t border-soft-grey space-y-3">
          <div className="text-sm">
            <p className="font-medium text-deep-teal truncate">{user?.full_name}</p>
            <p className="text-muted capitalize text-xs">{user?.role}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center gap-2 px-3 py-2 rounded-control text-sm font-medium text-status-danger-fg hover:bg-status-danger-bg/60 min-h-[40px]"
          >
            <LogOut className="h-4 w-4" aria-hidden="true" />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 min-w-0 flex flex-col pb-20 lg:pb-0">
        <header className="sticky top-0 z-30 h-16 bg-white/95 backdrop-blur border-b border-soft-grey px-4 sm:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <h1 className="font-display font-bold text-lg sm:text-xl text-deep-teal truncate">
              {title}
            </h1>
            {user?.is_demo && (
              <span className="hidden sm:inline-flex">
                <DemoDataBadge />
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            <div className="relative">
              <button
                type="button"
                onClick={() => setNotifOpen((o) => !o)}
                aria-label="Notifications"
                className="relative p-2.5 rounded-control hover:bg-soft-grey text-deep-teal min-h-[44px] min-w-[44px] inline-flex items-center justify-center"
              >
                <Bell className="h-5 w-5" aria-hidden="true" />
                {(notifData?.unread_count || 0) > 0 && (
                  <span className="absolute top-2 right-2 h-2.5 w-2.5 rounded-full bg-status-danger-fg" />
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 max-w-[90vw] card-surface p-4 z-50 space-y-3">
                  <div className="flex items-center justify-between">
                    <h2 className="font-display font-semibold text-base text-deep-teal">Notifications</h2>
                    {(notifData?.unread_count || 0) > 0 && (
                      <button
                        type="button"
                        onClick={handleReadAll}
                        className="text-xs font-medium text-deep-teal hover:underline"
                      >
                        Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-72 overflow-y-auto space-y-2">
                    {(notifData?.items || []).length === 0 ? (
                      <p className="text-sm text-muted py-3 text-center">You are all caught up.</p>
                    ) : (
                      notifData!.items.slice(0, 8).map((n) => (
                        <div
                          key={n.id}
                          className={`p-2.5 rounded-control border text-sm ${
                            n.is_read ? "border-soft-grey bg-warm-ivory/40" : "border-deep-teal/20 bg-status-info-bg/35"
                          }`}
                        >
                          <p className="font-medium text-deep-teal">{n.title}</p>
                          <p className="text-muted text-xs mt-0.5">{n.body}</p>
                          <p className="text-muted text-[11px] mt-1">{formatIST(n.created_at)}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>
            <span className="hidden sm:inline-flex">
              <StatusBadge tone="neutral" label={user?.role || ""} />
            </span>
          </div>
        </header>

        <main className="flex-1 w-full max-w-[1280px] mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
          {children}
        </main>
      </div>

      {/* Mobile Bottom Navigation */}
      <nav
        className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white border-t border-soft-grey flex items-stretch justify-around h-16"
        aria-label="Mobile navigation"
      >
        {mobilePrimaryItems.slice(0, 4).map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) =>
              `flex-1 flex flex-col items-center justify-center gap-0.5 text-[11px] font-medium ${
                isActive ? "text-deep-teal" : "text-muted"
              }`
            }
          >
            {item.icon}
            <span className="truncate max-w-[64px]">{item.label}</span>
          </NavLink>
        ))}
        <button
          type="button"
          onClick={() => setDrawerOpen(true)}
          className="flex-1 flex flex-col items-center justify-center gap-0.5 text-[11px] font-medium text-muted"
          aria-label="Open full menu"
        >
          <Menu className="h-5 w-5" />
          <span>Menu</span>
        </button>
      </nav>

      {/* Mobile Slide-Over Full Menu */}
      {drawerOpen && (
        <div className="lg:hidden fixed inset-0 z-50 bg-charcoal/40 flex justify-end">
          <div className="w-80 max-w-[85vw] bg-white h-full flex flex-col">
            <div className="h-16 px-4 flex items-center justify-between border-b border-soft-grey">
              <BrandMark />
              <button
                type="button"
                onClick={() => setDrawerOpen(false)}
                className="p-2 rounded-control hover:bg-soft-grey"
                aria-label="Close menu"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-3 space-y-1">
              {renderLinks(() => setDrawerOpen(false))}
            </div>
            <div className="p-4 border-t border-soft-grey">
              <button
                type="button"
                onClick={handleLogout}
                className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-control bg-status-danger-bg text-status-danger-fg font-medium text-sm"
              >
                <LogOut className="h-4 w-4" />
                <span>Sign out</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
