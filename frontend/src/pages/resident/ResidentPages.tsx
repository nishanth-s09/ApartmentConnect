import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bell,
  CalendarClock,
  CreditCard,
  HeartHandshake,
  Home,
  MessageSquare,
  Package,
  ShoppingBag,
  UserCircle,
  Vote,
  Wrench,
  Car,
  Droplets,
  PieChart,
} from "lucide-react";
import { apiRequest, ApiError, formatIST } from "../../api/client";
import type { FlatDTO, NotificationDTO } from "../../api/types";
import { useAuth } from "../../hooks/useAuth";
import { DashboardShell, type NavItem } from "../../components/layout/DashboardShell";
import { OverviewPanel } from "../../components/layout/OverviewPanel";
import { NoticesBoard } from "../shared/NoticesBoard";
import { ComplaintsCenter } from "../shared/ComplaintsCenter";
import { Button, Card, InputField, LoadingState, StatusBadge } from "../../components/ui";

const RESIDENT_NAV: NavItem[] = [
  { label: "Home", to: "/resident", icon: <Home className="h-4 w-4" />, end: true },
  { label: "Flat & Profile", to: "/resident/profile", icon: <UserCircle className="h-4 w-4" /> },
  { label: "Alerts", to: "/resident/alerts", icon: <Bell className="h-4 w-4" /> },
  { label: "Notices", to: "/resident/notices", icon: <Bell className="h-4 w-4" /> },
  { label: "Complaints", to: "/resident/complaints", icon: <MessageSquare className="h-4 w-4" /> },
  { label: "Payments", to: "#", icon: <CreditCard className="h-4 w-4" />, phaseBadge: "Phase 1C" },
  { label: "Bookings", to: "#", icon: <CalendarClock className="h-4 w-4" />, phaseBadge: "Phase 1C" },
  { label: "Finance Summary", to: "#", icon: <PieChart className="h-4 w-4" />, phaseBadge: "Phase 4" },
  { label: "Parcels", to: "#", icon: <Package className="h-4 w-4" />, phaseBadge: "Phase 5" },
  { label: "Parking", to: "#", icon: <Car className="h-4 w-4" />, phaseBadge: "Phase 5" },
  { label: "Services", to: "#", icon: <Wrench className="h-4 w-4" />, phaseBadge: "Phase 5" },
  { label: "Marketplace", to: "#", icon: <ShoppingBag className="h-4 w-4" />, phaseBadge: "Phase 6" },
  { label: "Help", to: "#", icon: <HeartHandshake className="h-4 w-4" />, phaseBadge: "Phase 6" },
  { label: "Voting", to: "#", icon: <Vote className="h-4 w-4" />, phaseBadge: "Phase 6" },
  { label: "Water Alerts", to: "#", icon: <Droplets className="h-4 w-4" />, phaseBadge: "Phase 7" },
];

const RESIDENT_MOBILE: NavItem[] = [
  { label: "Home", to: "/resident", icon: <Home className="h-5 w-5" />, end: true },
  { label: "Notices", to: "/resident/notices", icon: <Bell className="h-5 w-5" /> },
  { label: "Complaints", to: "/resident/complaints", icon: <MessageSquare className="h-5 w-5" /> },
  { label: "Profile", to: "/resident/profile", icon: <UserCircle className="h-5 w-5" /> },
];

export function ResidentShell({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <DashboardShell title={title} navItems={RESIDENT_NAV} mobilePrimaryItems={RESIDENT_MOBILE}>
      {children}
    </DashboardShell>
  );
}

export function ResidentHomePage() {
  const { user } = useAuth();
  const primaryFlat = user?.active_flats?.[0];
  return (
    <ResidentShell title="Resident Home">
      <OverviewPanel
        heading={`Welcome back, ${user?.full_name?.split(" ")[0] || "Resident"}`}
        subheading={
          primaryFlat
            ? `${primaryFlat.block_name} · Flat ${primaryFlat.flat_number} (${primaryFlat.residency_type})`
            : "Your account is active. Management can link your flat details from the Residents directory."
        }
        actions={[
          { label: "Raise a complaint", description: "Submit maintenance requests with optional photos and track progress.", to: "/resident/complaints" },
          { label: "Read community notices", description: "Check pinned announcements, schedules, and mark notices read.", to: "/resident/notices" },
          { label: "View flat & household", description: "Check co-residents, billing contact status, and update your phone.", to: "/resident/profile" },
        ]}
      />
    </ResidentShell>
  );
}

export function ResidentNoticesPage() {
  return (
    <ResidentShell title="Notice Board">
      <NoticesBoard isManagement={false} />
    </ResidentShell>
  );
}

export function ResidentComplaintsPage() {
  return (
    <ResidentShell title="My Complaints">
      <ComplaintsCenter isManagement={false} />
    </ResidentShell>
  );
}

export function ResidentProfilePage() {
  const { user, refreshAuth } = useAuth();
  const [profile, setProfile] = useState({ full_name: user?.full_name || "", phone: user?.phone || "" });
  const [pwForm, setPwForm] = useState({ current_password: "", new_password: "" });
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const primaryFlatId = user?.active_flats?.[0]?.flat_id;
  const { data: flatDetail } = useQuery({
    queryKey: ["my-flat", primaryFlatId],
    queryFn: () => apiRequest<{ flat: FlatDTO }>(`/api/v1/flats/${primaryFlatId}`),
    enabled: Boolean(primaryFlatId),
  });

  const handleProfileSave = async (e: FormEvent) => {
    e.preventDefault();
    setErrMsg(null);
    setFeedback(null);
    try {
      await apiRequest("/api/v1/profile", { method: "PATCH", json: profile });
      await refreshAuth();
      setFeedback("Profile updated.");
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not update profile.");
    }
  };

  const handlePasswordChange = async (e: FormEvent) => {
    e.preventDefault();
    setErrMsg(null);
    setFeedback(null);
    try {
      const res = await apiRequest<{ message: string }>("/api/v1/profile/change-password", {
        method: "POST",
        json: pwForm,
      });
      setPwForm({ current_password: "", new_password: "" });
      setFeedback(res.message);
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Password change failed.");
    }
  };

  return (
    <ResidentShell title="Flat & Profile">
      <div className="space-y-6">
        {feedback && <p className="p-3 rounded-control bg-status-success-bg text-status-success-fg text-sm font-medium">{feedback}</p>}
        {errMsg && <p role="alert" className="p-3 rounded-control bg-status-danger-bg text-status-danger-fg text-sm font-medium">{errMsg}</p>}

        {flatDetail?.flat && (
          <Card className="space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="font-display font-bold text-xl text-deep-teal">Flat {flatDetail.flat.flat_number}</h2>
                <p className="text-sm text-muted">{flatDetail.flat.block_name} · Floor {flatDetail.flat.floor_number}</p>
              </div>
              <StatusBadge tone="success" label={flatDetail.flat.occupancy_status?.replace("_", " ") || "Active"} />
            </div>
            <div className="divide-y divide-soft-grey border border-soft-grey rounded-control">
              {(flatDetail.flat.residencies || []).filter((r) => r.is_active).map((r) => (
                <div key={r.id} className="p-3 flex items-center justify-between text-sm">
                  <div>
                    <p className="font-medium text-deep-teal">{r.full_name} <span className="text-muted capitalize">({r.residency_type})</span></p>
                    <p className="text-xs text-muted">Moved in {r.move_in_date}</p>
                  </div>
                  {r.is_billing_contact && <StatusBadge tone="info" label="Billing contact" />}
                </div>
              ))}
            </div>
          </Card>
        )}

        <div className="grid md:grid-cols-2 gap-6">
          <Card className="space-y-4">
            <h3 className="font-display font-semibold text-lg text-deep-teal">Personal details</h3>
            <form onSubmit={handleProfileSave} className="space-y-4">
              <InputField label="Full name" required value={profile.full_name} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} />
              <InputField label="Phone number" value={profile.phone} onChange={(e) => setProfile({ ...profile, phone: e.target.value })} />
              <Button type="submit">Save Profile</Button>
            </form>
          </Card>

          <Card className="space-y-4">
            <h3 className="font-display font-semibold text-lg text-deep-teal">Change password</h3>
            <form onSubmit={handlePasswordChange} className="space-y-4">
              <InputField label="Current password" type="password" required value={pwForm.current_password} onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })} />
              <InputField label="New password" type="password" required hint="Minimum 10 chars, mixed." value={pwForm.new_password} onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })} />
              <Button type="submit" variant="secondary">Update Password</Button>
            </form>
          </Card>
        </div>
      </div>
    </ResidentShell>
  );
}

export function ResidentAlertsPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => apiRequest<{ unread_count: number; items: NotificationDTO[] }>("/api/v1/notifications"),
  });

  const markRead = async (id: string) => {
    await apiRequest(`/api/v1/notifications/${id}/read`, { method: "PATCH" });
    await qc.invalidateQueries({ queryKey: ["notifications"] });
    await qc.invalidateQueries({ queryKey: ["overview"] });
  };

  return (
    <ResidentShell title="Alerts & Notifications">
      {isLoading ? <LoadingState /> : (
        <Card className="p-0 overflow-hidden divide-y divide-soft-grey">
          {(data?.items || []).length === 0 ? (
            <div className="p-6 text-center text-sm text-muted">No notifications yet.</div>
          ) : (
            data!.items.map((n) => (
              <div key={n.id} className={`p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 ${n.is_read ? "" : "bg-status-info-bg/30"}`}>
                <div>
                  <p className="font-medium text-deep-teal text-sm">{n.title}</p>
                  <p className="text-sm text-muted">{n.body}</p>
                  <p className="text-xs text-muted mt-1">{formatIST(n.created_at)}</p>
                </div>
                {!n.is_read && <Button size="sm" variant="secondary" onClick={() => markRead(n.id)}>Mark read</Button>}
              </div>
            ))
          )}
        </Card>
      )}
    </ResidentShell>
  );
}
