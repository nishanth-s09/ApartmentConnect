import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Building2,
  ClipboardList,
  Home,
  MessageSquare,
  Settings,
  ShieldAlert,
  Users,
  Wrench,
  CalendarClock,
  CreditCard,
  Package,
  Car,
  HeartHandshake,
  Vote,
  Droplets,
  BarChart3,
  Cuboid,
  Bell,
} from "lucide-react";
import { apiRequest, ApiError, formatIST, formatPaiseToINR } from "../../api/client";
import type {
  AuditLogDTO,
  BlockDTO,
  ContactInquiryDTO,
  FlatDTO,
  LoginHistoryDTO,
  SocietySettingsDTO,
  UserDTO,
} from "../../api/types";
import { DashboardShell, type NavItem } from "../../components/layout/DashboardShell";
import { OverviewPanel } from "../../components/layout/OverviewPanel";
import { NoticesBoard } from "../shared/NoticesBoard";
import { ComplaintsCenter } from "../shared/ComplaintsCenter";
import {
  Button,
  Card,
  EmptyState,
  ErrorState,
  InputField,
  LoadingState,
  StatusBadge,
} from "../../components/ui";

export const MANAGEMENT_NAV: NavItem[] = [
  { label: "Overview", to: "/management", icon: <Home className="h-4 w-4" />, end: true },
  { label: "Residents", to: "/management/residents", icon: <Users className="h-4 w-4" /> },
  { label: "Flats & Blocks", to: "/management/flats", icon: <Building2 className="h-4 w-4" /> },
  { label: "Audit Logs", to: "/management/audit-logs", icon: <ClipboardList className="h-4 w-4" /> },
  { label: "Settings", to: "/management/settings", icon: <Settings className="h-4 w-4" /> },
  { label: "Notices", to: "/management/notices", icon: <Bell className="h-4 w-4" /> },
  { label: "Complaints", to: "/management/complaints", icon: <MessageSquare className="h-4 w-4" /> },
  { label: "Facilities", to: "#", icon: <CalendarClock className="h-4 w-4" />, phaseBadge: "Phase 1C" },
  { label: "Finance", to: "#", icon: <CreditCard className="h-4 w-4" />, phaseBadge: "Phase 1C" },
  { label: "Staff", to: "#", icon: <Wrench className="h-4 w-4" />, phaseBadge: "Phase 4" },
  { label: "Parcels", to: "#", icon: <Package className="h-4 w-4" />, phaseBadge: "Phase 5" },
  { label: "Parking", to: "#", icon: <Car className="h-4 w-4" />, phaseBadge: "Phase 5" },
  { label: "Community", to: "#", icon: <HeartHandshake className="h-4 w-4" />, phaseBadge: "Phase 6" },
  { label: "Polls", to: "#", icon: <Vote className="h-4 w-4" />, phaseBadge: "Phase 6" },
  { label: "Water", to: "#", icon: <Droplets className="h-4 w-4" />, phaseBadge: "Phase 7" },
  { label: "Building 3D", to: "#", icon: <Cuboid className="h-4 w-4" />, phaseBadge: "Phase 7" },
  { label: "Reports", to: "#", icon: <BarChart3 className="h-4 w-4" />, phaseBadge: "Phase 7" },
];

const MGMT_MOBILE_PRIMARY: NavItem[] = [
  { label: "Overview", to: "/management", icon: <Home className="h-5 w-5" />, end: true },
  { label: "Complaints", to: "/management/complaints", icon: <MessageSquare className="h-5 w-5" /> },
  { label: "Residents", to: "/management/residents", icon: <Users className="h-5 w-5" /> },
  { label: "Notices", to: "/management/notices", icon: <Bell className="h-5 w-5" /> },
];

export function ManagementShell({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <DashboardShell title={title} navItems={MANAGEMENT_NAV} mobilePrimaryItems={MGMT_MOBILE_PRIMARY}>
      {children}
    </DashboardShell>
  );
}

export function ManagementOverviewPage() {
  return (
    <ManagementShell title="Management Overview">
      <OverviewPanel
        heading="Community Control Center"
        subheading="Live counts derived directly from PostgreSQL records. Future modules are clearly marked by phase."
        actions={[
          { label: "Manage complaints", description: "Assign staff, resolve tickets, and monitor escalated SLAs.", to: "/management/complaints" },
          { label: "Post community notices", description: "Publish pinned announcements with priority and expiry.", to: "/management/notices" },
          { label: "Review resident approvals", description: "Approve or reject pending registrations and link flats.", to: "/management/residents" },
        ]}
      />
    </ManagementShell>
  );
}

export function ManagementNoticesPage() {
  return (
    <ManagementShell title="Notice Board">
      <NoticesBoard isManagement />
    </ManagementShell>
  );
}

export function ManagementComplaintsPage() {
  return (
    <ManagementShell title="Complaints & Escalation">
      <ComplaintsCenter isManagement />
    </ManagementShell>
  );
}

export function ManagementResidentsPage() {
  const qc = useQueryClient();
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [search, setSearch] = useState("");
  const [selectedPending, setSelectedPending] = useState<UserDTO | null>(null);
  const [approveFlatId, setApproveFlatId] = useState("");
  const [approveType, setApproveType] = useState<"owner" | "tenant" | "family_member">("owner");
  const [rejectReason, setRejectReason] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);
  const [createForm, setCreateForm] = useState({ full_name: "", email: "", phone: "", role: "security", password: "" });

  const { data: usersResp, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["mgmt-users", statusFilter, search],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (statusFilter !== "all") qs.set("status", statusFilter);
      if (search.trim()) qs.set("q", search.trim());
      qs.set("per_page", "50");
      return apiRequest<{ items: UserDTO[] }>(`/api/v1/users?${qs.toString()}`);
    },
  });

  const { data: flatsResp } = useQuery({
    queryKey: ["mgmt-flats-simple"],
    queryFn: () => apiRequest<{ items: FlatDTO[] }>("/api/v1/flats"),
  });

  const handleApprove = async (user: UserDTO) => {
    setErrMsg(null);
    setFeedback(null);
    try {
      await apiRequest(`/api/v1/users/${user.id}/approve`, {
        method: "POST",
        json: {
          flat_id: approveFlatId || null,
          residency_type: approveType,
          move_in_date: new Date().toISOString().slice(0, 10),
        },
      });
      setSelectedPending(null);
      setApproveFlatId("");
      setFeedback(`Approved ${user.full_name}.`);
      await qc.invalidateQueries({ queryKey: ["mgmt-users"] });
      await qc.invalidateQueries({ queryKey: ["overview"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Approval failed.");
    }
  };

  const handleReject = async (user: UserDTO) => {
    if (rejectReason.trim().length < 3) {
      setErrMsg("Please enter a short rejection reason (min 3 characters).");
      return;
    }
    setErrMsg(null);
    try {
      await apiRequest(`/api/v1/users/${user.id}/reject`, {
        method: "POST",
        json: { reason: rejectReason.trim() },
      });
      setSelectedPending(null);
      setRejectReason("");
      setFeedback(`Rejected ${user.full_name}.`);
      await qc.invalidateQueries({ queryKey: ["mgmt-users"] });
      await qc.invalidateQueries({ queryKey: ["overview"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Rejection failed.");
    }
  };

  const handleStatusChange = async (user: UserDTO, nextStatus: "active" | "deactivated" | "archived") => {
    setErrMsg(null);
    try {
      await apiRequest(`/api/v1/users/${user.id}/status`, {
        method: "PATCH",
        json: { status: nextStatus, reason: `Updated from Management Residents view` },
      });
      setFeedback(`${user.full_name} marked ${nextStatus}.`);
      await qc.invalidateQueries({ queryKey: ["mgmt-users"] });
      await qc.invalidateQueries({ queryKey: ["overview"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Status update failed.");
    }
  };

  const handleCreateAccount = async (e: FormEvent) => {
    e.preventDefault();
    setErrMsg(null);
    setFeedback(null);
    try {
      await apiRequest("/api/v1/users", { method: "POST", json: createForm });
      setFeedback(`Created ${createForm.role} account for ${createForm.email}.`);
      setCreateForm({ full_name: "", email: "", phone: "", role: "security", password: "" });
      await qc.invalidateQueries({ queryKey: ["mgmt-users"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Account creation failed.");
    }
  };

  const statusTone = (status: string) =>
    status === "active" ? "success" : status === "pending" ? "warning" : status === "rejected" ? "danger" : "neutral";

  return (
    <ManagementShell title="Residents & Accounts">
      <div className="space-y-6">
        {feedback && <p className="p-3 rounded-control bg-status-success-bg text-status-success-fg text-sm font-medium">{feedback}</p>}
        {errMsg && <p role="alert" className="p-3 rounded-control bg-status-danger-bg text-status-danger-fg text-sm font-medium">{errMsg}</p>}

        {/* Filters */}
        <Card className="p-4 flex flex-col sm:flex-row gap-3 items-stretch sm:items-end justify-between">
          <div className="flex flex-wrap gap-2">
            {["all", "pending", "active", "rejected", "deactivated"].map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setStatusFilter(s)}
                className={`px-3 py-2 rounded-control text-sm font-medium capitalize ${
                  statusFilter === s ? "bg-deep-teal text-warm-ivory" : "bg-soft-grey/70 text-charcoal hover:bg-soft-grey"
                }`}
              >
                {s}
              </button>
            ))}
          </div>
          <input
            type="search"
            placeholder="Search name, email, or phone..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="min-h-[40px] px-3 py-1.5 border border-soft-grey rounded-control text-sm bg-white sm:w-64"
          />
        </Card>

        {isLoading && <LoadingState label="Loading accounts..." />}
        {isError && <ErrorState message={error instanceof Error ? error.message : "Error"} onRetry={() => void refetch()} />}
        {usersResp && usersResp.items.length === 0 && (
          <EmptyState title="No accounts match" description="Try adjusting the status filter or search query." />
        )}

        {usersResp && usersResp.items.length > 0 && (
          <Card className="p-0 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-soft-grey/50 text-deep-teal">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Person</th>
                    <th className="px-4 py-3 font-semibold">Role</th>
                    <th className="px-4 py-3 font-semibold">Status</th>
                    <th className="px-4 py-3 font-semibold">Flats</th>
                    <th className="px-4 py-3 font-semibold text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-soft-grey">
                  {usersResp.items.map((u) => (
                    <tr key={u.id}>
                      <td className="px-4 py-3">
                        <p className="font-medium text-deep-teal">{u.full_name}</p>
                        <p className="text-muted text-xs">{u.email}</p>
                        {u.registration_note && u.status === "pending" && (
                          <p className="text-xs text-charcoal mt-1">Note: {u.registration_note}</p>
                        )}
                      </td>
                      <td className="px-4 py-3 capitalize">{u.role}</td>
                      <td className="px-4 py-3"><StatusBadge tone={statusTone(u.status)} label={u.status} /></td>
                      <td className="px-4 py-3 text-muted">
                        {(u.active_flats || []).length > 0
                          ? u.active_flats!.map((f) => `${f.flat_number} (${f.residency_type})`).join(", ")
                          : "—"}
                      </td>
                      <td className="px-4 py-3 text-right space-x-2 whitespace-nowrap">
                        {u.status === "pending" && u.role === "resident" && (
                          <Button size="sm" onClick={() => setSelectedPending(u)}>Review</Button>
                        )}
                        {u.status === "active" && (
                          <Button size="sm" variant="secondary" onClick={() => handleStatusChange(u, "deactivated")}>
                            Deactivate
                          </Button>
                        )}
                        {u.status === "deactivated" && (
                          <Button size="sm" variant="secondary" onClick={() => handleStatusChange(u, "active")}>
                            Reactivate
                          </Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )}

        {/* Approval / Rejection Panel */}
        {selectedPending && (
          <Card className="border-deep-teal/30 space-y-4">
            <h3 className="font-display font-semibold text-lg text-deep-teal">
              Review registration: {selectedPending.full_name}
            </h3>
            <div className="grid sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="block text-sm font-medium text-deep-teal">Link to flat (optional)</label>
                <select
                  value={approveFlatId}
                  onChange={(e) => setApproveFlatId(e.target.value)}
                  className="w-full min-h-[44px] px-3 border border-soft-grey rounded-control bg-white text-sm"
                >
                  <option value="">Approve without linking yet</option>
                  {(flatsResp?.items || []).map((f) => (
                    <option key={f.id} value={f.id}>{f.flat_number} ({f.block_code})</option>
                  ))}
                </select>
              </div>
              <div className="space-y-1.5">
                <label className="block text-sm font-medium text-deep-teal">Residency type</label>
                <select
                  value={approveType}
                  onChange={(e) => setApproveType(e.target.value as "owner" | "tenant" | "family_member")}
                  className="w-full min-h-[44px] px-3 border border-soft-grey rounded-control bg-white text-sm"
                >
                  <option value="owner">Owner</option>
                  <option value="tenant">Tenant</option>
                  <option value="family_member">Family member</option>
                </select>
              </div>
            </div>
            <InputField
              label="Rejection reason (only if rejecting)"
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
            />
            <div className="flex flex-wrap gap-3">
              <Button onClick={() => handleApprove(selectedPending)}>Approve Resident</Button>
              <Button variant="danger" onClick={() => handleReject(selectedPending)}>Reject</Button>
              <Button variant="ghost" onClick={() => setSelectedPending(null)}>Cancel</Button>
            </div>
          </Card>
        )}

        {/* Create Management or Security Account */}
        <Card className="space-y-4">
          <h3 className="font-display font-semibold text-lg text-deep-teal">Create Management or Security account</h3>
          <form onSubmit={handleCreateAccount} className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 items-end">
            <InputField label="Full name" required value={createForm.full_name} onChange={(e) => setCreateForm({ ...createForm, full_name: e.target.value })} />
            <InputField label="Email" type="email" required value={createForm.email} onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })} />
            <InputField label="Phone" value={createForm.phone} onChange={(e) => setCreateForm({ ...createForm, phone: e.target.value })} />
            <div className="space-y-1.5">
              <label className="block text-sm font-medium text-deep-teal">Account role</label>
              <select
                value={createForm.role}
                onChange={(e) => setCreateForm({ ...createForm, role: e.target.value })}
                className="w-full min-h-[44px] px-3 border border-soft-grey rounded-control bg-white text-base"
              >
                <option value="security">Security</option>
                <option value="management">Management</option>
              </select>
            </div>
            <InputField
              label="Temporary password"
              type="password"
              required
              value={createForm.password}
              onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })}
            />
            <Button type="submit">Create Account</Button>
          </form>
        </Card>
      </div>
    </ManagementShell>
  );
}

export function ManagementFlatsPage() {
  const qc = useQueryClient();
  const [selectedBlock, setSelectedBlock] = useState<string>("all");
  const [selectedFlat, setSelectedFlat] = useState<FlatDTO | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const { data: blocksResp } = useQuery({
    queryKey: ["mgmt-blocks"],
    queryFn: () => apiRequest<{ items: BlockDTO[] }>("/api/v1/blocks"),
  });

  const { data: flatsResp, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["mgmt-flats", selectedBlock],
    queryFn: () => {
      const qs = new URLSearchParams({ include_residents: "true" });
      if (selectedBlock !== "all") qs.set("block_id", selectedBlock);
      return apiRequest<{ items: FlatDTO[] }>(`/api/v1/flats?${qs.toString()}`);
    },
  });

  const handleMoveOut = async (residencyId: string) => {
    setErrMsg(null);
    setFeedback(null);
    try {
      const updated = await apiRequest<{ flat: FlatDTO }>(`/api/v1/residencies/${residencyId}/move-out`, {
        method: "PATCH",
        json: { move_out_date: new Date().toISOString().slice(0, 10), reason: "Recorded from Management Flats view" },
      });
      setSelectedFlat(updated.flat);
      setFeedback("Resident moved out. Access revoked if no other active flats remain; history preserved.");
      await qc.invalidateQueries({ queryKey: ["mgmt-flats"] });
      await qc.invalidateQueries({ queryKey: ["mgmt-blocks"] });
      await qc.invalidateQueries({ queryKey: ["overview"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not record move-out.");
    }
  };

  const handleSetBillingContact = async (flatId: string, userId: string) => {
    setErrMsg(null);
    try {
      const updated = await apiRequest<{ flat: FlatDTO }>(`/api/v1/flats/${flatId}`, {
        method: "PATCH",
        json: { billing_contact_user_id: userId, reason: "Management override" },
      });
      setSelectedFlat(updated.flat);
      setFeedback("Billing contact updated.");
      await qc.invalidateQueries({ queryKey: ["mgmt-flats"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not update billing contact.");
    }
  };

  return (
    <ManagementShell title="Flats & Blocks">
      <div className="space-y-6">
        {feedback && <p className="p-3 rounded-control bg-status-success-bg text-status-success-fg text-sm font-medium">{feedback}</p>}
        {errMsg && <p role="alert" className="p-3 rounded-control bg-status-danger-bg text-status-danger-fg text-sm font-medium">{errMsg}</p>}

        {/* Block cards (live DB occupancy) */}
        <div className="grid sm:grid-cols-3 gap-4">
          {(blocksResp?.items || []).map((b) => (
            <button
              key={b.id}
              type="button"
              onClick={() => setSelectedBlock(selectedBlock === b.id ? "all" : b.id)}
              className={`card-surface p-5 text-left transition-colors ${
                selectedBlock === b.id ? "border-deep-teal bg-sage/15" : "hover:border-deep-teal/35"
              }`}
            >
              <p className="font-display font-bold text-lg text-deep-teal">{b.name}</p>
              <p className="text-sm text-muted tabular-nums mt-1">
                {b.occupied_flats} / {b.total_flats} occupied ({b.occupancy_percent}%)
              </p>
            </button>
          ))}
        </div>

        {isLoading && <LoadingState label="Loading flats..." />}
        {isError && <ErrorState message={error instanceof Error ? error.message : "Error"} onRetry={() => void refetch()} />}

        {flatsResp && (
          <div className="grid sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
            {flatsResp.items.map((f) => (
              <button
                key={f.id}
                type="button"
                onClick={() => setSelectedFlat(f)}
                className={`p-3 rounded-control border text-left transition-colors ${
                  selectedFlat?.id === f.id
                    ? "bg-deep-teal text-warm-ivory border-deep-teal"
                    : f.occupancy_status === "vacant"
                    ? "bg-white border-soft-grey text-charcoal hover:border-deep-teal/40"
                    : "bg-status-success-bg/50 border-sage/60 text-deep-teal hover:border-deep-teal"
                }`}
              >
                <p className="font-display font-bold text-base tabular-nums">{f.flat_number}</p>
                <p className={`text-xs capitalize ${selectedFlat?.id === f.id ? "text-warm-ivory/80" : "text-muted"}`}>
                  {f.occupancy_status?.replace("_", " ")}
                </p>
              </button>
            ))}
          </div>
        )}

        {selectedFlat && (
          <Card className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-display font-bold text-xl text-deep-teal">Flat {selectedFlat.flat_number}</h3>
                <p className="text-sm text-muted">{selectedFlat.block_name} · Floor {selectedFlat.floor_number}</p>
              </div>
              <StatusBadge
                tone={selectedFlat.occupancy_status === "vacant" ? "neutral" : "success"}
                label={selectedFlat.occupancy_status?.replace("_", " ") || ""}
              />
            </div>
            {(selectedFlat.residencies || []).length === 0 ? (
              <p className="text-sm text-muted">No residents linked yet. Approve a resident or link one from the Residents view.</p>
            ) : (
              <div className="divide-y divide-soft-grey border border-soft-grey rounded-control">
                {selectedFlat.residencies!.map((r) => (
                  <div key={r.id} className="p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                    <div>
                      <p className="font-medium text-deep-teal">
                        {r.full_name} <span className="text-xs text-muted capitalize">({r.residency_type})</span>
                      </p>
                      <p className="text-xs text-muted">
                        {r.email} · Move-in {r.move_in_date}
                        {r.move_out_date ? ` · Move-out ${r.move_out_date}` : ""}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      {r.is_billing_contact && <StatusBadge tone="info" label="Billing contact" />}
                      {r.is_active && !r.is_billing_contact && (
                        <Button size="sm" variant="secondary" onClick={() => handleSetBillingContact(selectedFlat.id, r.user_id)}>
                          Set billing contact
                        </Button>
                      )}
                      {r.is_active && (
                        <Button size="sm" variant="danger" onClick={() => handleMoveOut(r.id)}>
                          Mark move-out
                        </Button>
                      )}
                      {!r.is_active && <StatusBadge tone="neutral" label="History" />}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        )}
      </div>
    </ManagementShell>
  );
}

export function ManagementAuditPage() {
  const [tab, setTab] = useState<"audit" | "logins">("audit");
  const { data: auditData, isLoading: auditLoading } = useQuery({
    queryKey: ["audit-logs"],
    queryFn: () => apiRequest<{ items: AuditLogDTO[] }>("/api/v1/audit-logs?per_page=50"),
    enabled: tab === "audit",
  });
  const { data: loginData, isLoading: loginLoading } = useQuery({
    queryKey: ["login-history"],
    queryFn: () => apiRequest<{ items: LoginHistoryDTO[] }>("/api/v1/login-history?per_page=50"),
    enabled: tab === "logins",
  });

  return (
    <ManagementShell title="Audit Logs & Login History">
      <div className="space-y-4">
        <div className="flex gap-2">
          <Button variant={tab === "audit" ? "primary" : "secondary"} size="sm" onClick={() => setTab("audit")}>
            Audit Logs
          </Button>
          <Button variant={tab === "logins" ? "primary" : "secondary"} size="sm" onClick={() => setTab("logins")}>
            Login History
          </Button>
        </div>

        {tab === "audit" && (
          auditLoading ? <LoadingState /> : (
            <Card className="p-0 overflow-hidden divide-y divide-soft-grey">
              {(auditData?.items || []).map((a) => (
                <div key={a.id} className="p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-sm">
                  <div>
                    <p className="font-medium text-deep-teal">{a.action.replace(/_/g, " ")}</p>
                    <p className="text-muted text-xs">{a.actor_name} ({a.actor_role}) · {a.entity_type} {a.reason ? `· ${a.reason}` : ""}</p>
                  </div>
                  <span className="text-xs text-muted tabular-nums">{formatIST(a.created_at)}</span>
                </div>
              ))}
              {(auditData?.items || []).length === 0 && <div className="p-6 text-center text-sm text-muted">No audit records yet.</div>}
            </Card>
          )
        )}

        {tab === "logins" && (
          loginLoading ? <LoadingState /> : (
            <Card className="p-0 overflow-hidden divide-y divide-soft-grey">
              {(loginData?.items || []).map((l) => (
                <div key={l.id} className="p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-sm">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-medium text-deep-teal">{l.email_attempted}</p>
                      <StatusBadge tone={l.success ? "success" : "danger"} label={l.success ? "Success" : "Failed"} />
                      {l.is_suspicious && <StatusBadge tone="warning" label="Suspicious" />}
                    </div>
                    <p className="text-muted text-xs">
                      IP {l.ip_address || "unknown"} {l.failure_reason ? `· ${l.failure_reason}` : ""} {l.suspicious_reason ? `· ${l.suspicious_reason}` : ""}
                    </p>
                  </div>
                  <span className="text-xs text-muted tabular-nums">{formatIST(l.created_at)}</span>
                </div>
              ))}
            </Card>
          )
        )}
      </div>
    </ManagementShell>
  );
}

export function ManagementSettingsPage() {
  const qc = useQueryClient();
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const { data: settingsResp, isLoading } = useQuery({
    queryKey: ["settings"],
    queryFn: () => apiRequest<{ settings: SocietySettingsDTO }>("/api/v1/settings"),
  });
  const { data: inquiriesResp } = useQuery({
    queryKey: ["contact-inquiries"],
    queryFn: () => apiRequest<{ items: ContactInquiryDTO[] }>("/api/v1/contact-inquiries"),
  });

  const [form, setForm] = useState<Partial<SocietySettingsDTO>>({});
  const s = { ...(settingsResp?.settings || {}), ...form } as SocietySettingsDTO;

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    setErrMsg(null);
    try {
      await apiRequest("/api/v1/settings", {
        method: "PATCH",
        json: {
          apartment_name: s.apartment_name,
          default_maintenance_paise: Number(s.default_maintenance_paise),
          due_day_of_month: Number(s.due_day_of_month),
          late_fee_paise: Number(s.late_fee_paise),
          parking_capacity: Number(s.parking_capacity),
        },
      });
      setForm({});
      setFeedback("Settings saved. Billing changes apply to future invoices only.");
      await qc.invalidateQueries({ queryKey: ["settings"] });
      await qc.invalidateQueries({ queryKey: ["public-campus"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not save settings.");
    }
  };

  if (isLoading) return <ManagementShell title="Settings"><LoadingState /></ManagementShell>;

  return (
    <ManagementShell title="Settings & Inquiries">
      <div className="space-y-6">
        {feedback && <p className="p-3 rounded-control bg-status-success-bg text-status-success-fg text-sm font-medium">{feedback}</p>}
        {errMsg && <p role="alert" className="p-3 rounded-control bg-status-danger-bg text-status-danger-fg text-sm font-medium">{errMsg}</p>}

        <Card className="space-y-4">
          <div className="flex items-start justify-between gap-2">
            <div>
              <h2 className="font-display font-bold text-xl text-deep-teal">Society & Billing Settings</h2>
              <p className="text-sm text-muted">Money values are stored strictly in integer paise (100 paise = ₹1). Changes apply to future bills only.</p>
            </div>
            <ShieldAlert className="h-5 w-5 text-deep-teal shrink-0" aria-hidden="true" />
          </div>
          <form onSubmit={handleSave} className="grid sm:grid-cols-2 gap-4">
            <InputField
              label="Apartment name"
              value={s.apartment_name || ""}
              onChange={(e) => setForm({ ...form, apartment_name: e.target.value })}
            />
            <InputField
              label="Parking capacity"
              type="number"
              min={0}
              value={String(s.parking_capacity ?? 60)}
              onChange={(e) => setForm({ ...form, parking_capacity: Number(e.target.value) })}
            />
            <InputField
              label="Default monthly maintenance (paise)"
              type="number"
              hint={`Displays as ${formatPaiseToINR(Number(s.default_maintenance_paise || 0))}`}
              value={String(s.default_maintenance_paise ?? 200000)}
              onChange={(e) => setForm({ ...form, default_maintenance_paise: Number(e.target.value) })}
            />
            <InputField
              label="One-time late fee (paise)"
              type="number"
              hint={`Displays as ${formatPaiseToINR(Number(s.late_fee_paise || 0))}`}
              value={String(s.late_fee_paise ?? 10000)}
              onChange={(e) => setForm({ ...form, late_fee_paise: Number(e.target.value) })}
            />
            <InputField
              label="Billing due day of month (1–28)"
              type="number"
              min={1}
              max={28}
              value={String(s.due_day_of_month ?? 10)}
              onChange={(e) => setForm({ ...form, due_day_of_month: Number(e.target.value) })}
            />
            <div className="flex items-end">
              <Button type="submit">Save Settings</Button>
            </div>
          </form>
        </Card>

        <Card className="space-y-4">
          <h3 className="font-display font-semibold text-lg text-deep-teal">Public Homepage Inquiries</h3>
          {(inquiriesResp?.items || []).length === 0 ? (
            <p className="text-sm text-muted">No inquiries received yet.</p>
          ) : (
            <div className="divide-y divide-soft-grey">
              {inquiriesResp!.items.map((inq) => (
                <div key={inq.id} className="py-3 flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2 text-sm">
                  <div>
                    <p className="font-medium text-deep-teal">{inq.subject} <span className="text-muted font-normal">— {inq.name} ({inq.email})</span></p>
                    <p className="text-muted mt-0.5">{inq.message}</p>
                  </div>
                  <StatusBadge tone={inq.status === "resolved" ? "success" : inq.status === "new" ? "warning" : "neutral"} label={inq.status} />
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </ManagementShell>
  );
}
