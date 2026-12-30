import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  Bell,
  Building2,
  ClipboardCheck,
  Package,
  ShieldCheck,
  Users,
} from "lucide-react";
import { apiRequest, formatIST } from "../../api/client";
import type { FlatDTO, NotificationDTO } from "../../api/types";
import { DashboardShell, type NavItem } from "../../components/layout/DashboardShell";
import { OverviewPanel } from "../../components/layout/OverviewPanel";
import { NoticesBoard } from "../shared/NoticesBoard";
import { Card, LoadingState, StatusBadge } from "../../components/ui";

const SECURITY_NAV: NavItem[] = [
  { label: "Entry & Exit", to: "/security", icon: <ShieldCheck className="h-5 w-5" />, end: true },
  { label: "Notices", to: "/security/notices", icon: <Bell className="h-5 w-5" /> },
  { label: "Directory", to: "/security/directory", icon: <Building2 className="h-5 w-5" /> },
  { label: "Activity", to: "/security/activity", icon: <Activity className="h-5 w-5" /> },
  { label: "Attendance", to: "#", icon: <ClipboardCheck className="h-5 w-5" />, phaseBadge: "Phase 4" },
  { label: "Parcels", to: "#", icon: <Package className="h-5 w-5" />, phaseBadge: "Phase 5" },
  { label: "Visitors", to: "#", icon: <Users className="h-5 w-5" />, phaseBadge: "Phase 5" },
  { label: "Incidents", to: "#", icon: <AlertTriangle className="h-5 w-5" />, phaseBadge: "Phase 5" },
];

const SECURITY_MOBILE: NavItem[] = [
  { label: "Gate", to: "/security", icon: <ShieldCheck className="h-5 w-5" />, end: true },
  { label: "Notices", to: "/security/notices", icon: <Bell className="h-5 w-5" /> },
  { label: "Directory", to: "/security/directory", icon: <Building2 className="h-5 w-5" /> },
  { label: "Activity", to: "/security/activity", icon: <Activity className="h-5 w-5" /> },
];

export function SecurityShell({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <DashboardShell title={title} navItems={SECURITY_NAV} mobilePrimaryItems={SECURITY_MOBILE}>
      {children}
    </DashboardShell>
  );
}

export function SecurityHomePage() {
  return (
    <SecurityShell title="Security Gatehouse">
      <div className="space-y-6">
        {/* Large touch-target gate actions (>= 52px height) */}
        <div className="grid sm:grid-cols-2 gap-4">
          <Link
            to="/security/directory"
            className="min-h-[64px] px-6 py-4 rounded-card bg-deep-teal text-warm-ivory flex items-center gap-4 shadow-soft hover:bg-[#122e2b] transition-colors"
          >
            <Building2 className="h-7 w-7 shrink-0" aria-hidden="true" />
            <div>
              <p className="font-display font-bold text-lg">Flat & Block Directory</p>
              <p className="text-sm text-warm-ivory/80">Quick gate lookup (block & flat codes only)</p>
            </div>
          </Link>
          <Link
            to="/security/activity"
            className="min-h-[64px] px-6 py-4 rounded-card bg-white border border-soft-grey text-deep-teal flex items-center gap-4 shadow-soft hover:border-deep-teal/40 transition-colors"
          >
            <Activity className="h-7 w-7 shrink-0" aria-hidden="true" />
            <div>
              <p className="font-display font-bold text-lg">Shift Activity Timeline</p>
              <p className="text-sm text-muted">Review alerts & gate notices</p>
            </div>
          </Link>
        </div>

        <OverviewPanel
          heading="Gatehouse Status"
          subheading="Security access is strictly isolated from resident administration, invoices, payments, and salaries."
          actions={[]}
        />
      </div>
    </SecurityShell>
  );
}

export function SecurityDirectoryPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["security-flats"],
    queryFn: () => apiRequest<{ items: FlatDTO[] }>("/api/v1/flats"),
  });

  return (
    <SecurityShell title="Block & Flat Reference">
      {isLoading ? <LoadingState /> : (
        <div className="space-y-4">
          <StatusBadge tone="info" label="Non-personal gate reference only" />
          <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 gap-3">
            {(data?.items || []).map((f) => (
              <Card key={f.id} className="p-4 text-center">
                <p className="font-display font-bold text-lg text-deep-teal tabular-nums">{f.flat_number}</p>
                <p className="text-xs text-muted">Floor {f.floor_number}</p>
              </Card>
            ))}
          </div>
        </div>
      )}
    </SecurityShell>
  );
}

export function SecurityNoticesPage() {
  return (
    <SecurityShell title="Community Notices">
      <NoticesBoard isManagement={false} />
    </SecurityShell>
  );
}

export function SecurityActivityPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => apiRequest<{ unread_count: number; items: NotificationDTO[] }>("/api/v1/notifications"),
  });

  return (
    <SecurityShell title="Activity Timeline">
      {isLoading ? <LoadingState /> : (
        <Card className="p-0 overflow-hidden divide-y divide-soft-grey">
          {(data?.items || []).length === 0 ? (
            <div className="p-6 text-center text-sm text-muted">
              No gate alerts yet. Live visitor, domestic help, parcel, and incident feeds arrive in Phases 4 and 5.
            </div>
          ) : (
            data!.items.map((n) => (
              <div key={n.id} className="p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                <div>
                  <p className="font-medium text-deep-teal text-sm">{n.title}</p>
                  <p className="text-sm text-muted">{n.body}</p>
                </div>
                <span className="text-xs text-muted tabular-nums">{formatIST(n.created_at)}</span>
              </div>
            ))
          )}
        </Card>
      )}
    </SecurityShell>
  );
}
