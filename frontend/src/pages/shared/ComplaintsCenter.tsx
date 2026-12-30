import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, MessageSquare, Plus, Search, Upload } from "lucide-react";
import { apiRequest, ApiError, formatIST } from "../../api/client";
import type { ComplaintDTO, StaffOptionDTO } from "../../api/types";
import {
  Button,
  Card,
  DemoDataBadge,
  EmptyState,
  ErrorState,
  InputField,
  LoadingState,
  StatusBadge,
} from "../../components/ui";

const CATEGORIES = [
  "electrical",
  "plumbing",
  "carpentry",
  "housekeeping",
  "elevator",
  "water",
  "parking",
  "security",
  "noise",
  "other",
];
const PRIORITIES = ["low", "medium", "high", "urgent"] as const;
const STATUSES = ["open", "in_progress", "resolved", "closed", "reopened"] as const;

function statusTone(status: string) {
  if (status === "resolved" || status === "closed") return "success" as const;
  if (status === "in_progress") return "info" as const;
  if (status === "reopened") return "warning" as const;
  return "neutral" as const;
}

function priorityTone(priority: string) {
  if (priority === "urgent") return "danger" as const;
  if (priority === "high") return "warning" as const;
  if (priority === "medium") return "info" as const;
  return "neutral" as const;
}

export function ComplaintsCenter({ isManagement }: { isManagement: boolean }) {
  const qc = useQueryClient();
  const [statusFilter, setStatusFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [escalatedOnly, setEscalatedOnly] = useState(false);
  const [search, setSearch] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState({
    title: "",
    description: "",
    category: "electrical",
    priority: "medium",
  });
  const [photoFile, setPhotoFile] = useState<File | null>(null);
  const [assignStaffId, setAssignStaffId] = useState("");
  const [statusNote, setStatusNote] = useState("");
  const [commentText, setCommentText] = useState("");

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["complaints", statusFilter, categoryFilter, escalatedOnly, search],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (statusFilter) qs.set("status", statusFilter);
      if (categoryFilter) qs.set("category", categoryFilter);
      if (escalatedOnly) qs.set("escalated", "true");
      if (search.trim()) qs.set("q", search.trim());
      const query = qs.toString();
      return apiRequest<{ items: ComplaintDTO[] }>(`/api/v1/complaints${query ? `?${query}` : ""}`);
    },
  });

  const { data: detailResp } = useQuery({
    queryKey: ["complaint-detail", selectedId],
    queryFn: () => apiRequest<{ complaint: ComplaintDTO }>(`/api/v1/complaints/${selectedId}`),
    enabled: Boolean(selectedId),
  });

  const { data: staffOptionsResp } = useQuery({
    queryKey: ["complaint-staff-options"],
    queryFn: () => apiRequest<{ items: StaffOptionDTO[] }>("/api/v1/complaints/staff-options"),
    enabled: isManagement,
  });

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setErrMsg(null);
    setFeedback(null);
    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.set("title", form.title);
      fd.set("description", form.description);
      fd.set("category", form.category);
      fd.set("priority", form.priority);
      if (photoFile) fd.set("photo", photoFile);

      const res = await apiRequest<{ complaint: ComplaintDTO }>("/api/v1/complaints", {
        method: "POST",
        body: fd,
      });
      setForm({ title: "", description: "", category: "electrical", priority: "medium" });
      setPhotoFile(null);
      setShowCreate(false);
      setSelectedId(res.complaint.id);
      setFeedback("Complaint submitted. Management has been notified.");
      await qc.invalidateQueries({ queryKey: ["complaints"] });
      await qc.invalidateQueries({ queryKey: ["overview"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not submit complaint.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleAssign = async (complaint: ComplaintDTO) => {
    if (!assignStaffId) {
      setErrMsg("Please select a staff member to assign.");
      return;
    }
    setErrMsg(null);
    setFeedback(null);
    try {
      await apiRequest(`/api/v1/complaints/${complaint.id}/assign`, {
        method: "PATCH",
        json: { staff_id: assignStaffId, note: statusNote.trim() || undefined },
      });
      setStatusNote("");
      setAssignStaffId("");
      setFeedback("Complaint assigned and resident notified.");
      await qc.invalidateQueries({ queryKey: ["complaints"] });
      await qc.invalidateQueries({ queryKey: ["complaint-detail", complaint.id] });
      await qc.invalidateQueries({ queryKey: ["overview"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not assign complaint.");
    }
  };

  const handleStatus = async (complaint: ComplaintDTO, nextStatus: string) => {
    setErrMsg(null);
    setFeedback(null);
    try {
      await apiRequest(`/api/v1/complaints/${complaint.id}/status`, {
        method: "PATCH",
        json: { status: nextStatus, note: statusNote.trim() || undefined },
      });
      setStatusNote("");
      setFeedback(`Status updated to ${nextStatus.replace("_", " ")}.`);
      await qc.invalidateQueries({ queryKey: ["complaints"] });
      await qc.invalidateQueries({ queryKey: ["complaint-detail", complaint.id] });
      await qc.invalidateQueries({ queryKey: ["overview"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not update status.");
    }
  };

  const handleComment = async (e: FormEvent, complaint: ComplaintDTO) => {
    e.preventDefault();
    if (commentText.trim().length < 2) return;
    setErrMsg(null);
    try {
      await apiRequest(`/api/v1/complaints/${complaint.id}/comments`, {
        method: "POST",
        json: { note: commentText.trim() },
      });
      setCommentText("");
      await qc.invalidateQueries({ queryKey: ["complaint-detail", complaint.id] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not post comment.");
    }
  };

  const active = detailResp?.complaint || null;

  return (
    <div className="space-y-6">
      {feedback && (
        <p className="p-3 rounded-control bg-status-success-bg text-status-success-fg text-sm font-medium">
          {feedback}
        </p>
      )}
      {errMsg && (
        <p role="alert" className="p-3 rounded-control bg-status-danger-bg text-status-danger-fg text-sm font-medium">
          {errMsg}
        </p>
      )}

      {/* Search & Filters */}
      <Card className="p-4 space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="relative flex-1 max-w-md">
            <Search className="h-4 w-4 text-muted absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
            <input
              type="search"
              placeholder="Search complaints..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full min-h-[42px] pl-9 pr-3 py-1.5 border border-soft-grey rounded-control bg-white text-sm"
            />
          </div>
          {!isManagement && (
            <Button size="sm" onClick={() => setShowCreate((v) => !v)}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              <span>{showCreate ? "Close Form" : "Raise Complaint"}</span>
            </Button>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2.5 text-sm">
          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="min-h-[38px] px-3 border border-soft-grey rounded-control bg-white text-sm capitalize"
          >
            <option value="">All statuses</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>{s.replace("_", " ")}</option>
            ))}
          </select>
          <select
            aria-label="Filter by category"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="min-h-[38px] px-3 border border-soft-grey rounded-control bg-white text-sm capitalize"
          >
            <option value="">All categories</option>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <label className="inline-flex items-center gap-2 text-sm text-charcoal ml-1">
            <input
              type="checkbox"
              checked={escalatedOnly}
              onChange={(e) => setEscalatedOnly(e.target.checked)}
            />
            <span>Escalated only</span>
          </label>
        </div>
      </Card>

      {/* Resident Submit Form */}
      {!isManagement && showCreate && (
        <Card className="border-deep-teal/30 space-y-4">
          <h2 className="font-display font-semibold text-lg text-deep-teal">Raise a new complaint</h2>
          <form onSubmit={handleCreate} className="space-y-4">
            <InputField
              label="Short title"
              required
              minLength={3}
              placeholder="e.g. Bathroom tap leaking continuously"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
            <div className="grid sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="block text-sm font-medium text-deep-teal">Category</label>
                <select
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value })}
                  className="w-full min-h-[44px] px-3 border border-soft-grey rounded-control bg-white text-sm capitalize"
                >
                  {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
              <div className="space-y-1.5">
                <label className="block text-sm font-medium text-deep-teal">Priority</label>
                <select
                  value={form.priority}
                  onChange={(e) => setForm({ ...form, priority: e.target.value })}
                  className="w-full min-h-[44px] px-3 border border-soft-grey rounded-control bg-white text-sm capitalize"
                >
                  {PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
                </select>
              </div>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="complaint-desc" className="block text-sm font-medium text-deep-teal">Description</label>
              <textarea
                id="complaint-desc"
                required
                minLength={10}
                rows={4}
                placeholder="Describe the issue and location clearly..."
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                className="w-full px-3.5 py-2.5 text-base bg-white border border-soft-grey rounded-control focus:outline-none focus:ring-2 focus:ring-deep-teal/30 focus:border-deep-teal"
              />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="complaint-photo" className="block text-sm font-medium text-deep-teal">
                Photo attachment (optional — JPG, PNG, WebP up to 5 MB)
              </label>
              <label
                htmlFor="complaint-photo"
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-control border border-soft-grey bg-white text-sm text-deep-teal cursor-pointer hover:bg-soft-grey/50"
              >
                <Upload className="h-4 w-4" aria-hidden="true" />
                <span>{photoFile ? photoFile.name : "Choose image file"}</span>
              </label>
              <input
                id="complaint-photo"
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="sr-only"
                onChange={(e) => setPhotoFile(e.target.files?.[0] || null)}
              />
            </div>
            <div className="flex flex-wrap gap-3">
              <Button type="submit" loading={submitting}>Submit Complaint</Button>
              <Button type="button" variant="ghost" onClick={() => setShowCreate(false)}>Cancel</Button>
            </div>
          </form>
        </Card>
      )}

      {isLoading && <LoadingState label="Loading complaints..." />}
      {isError && <ErrorState message={error instanceof Error ? error.message : "Error loading complaints."} onRetry={() => void refetch()} />}

      {data && data.items.length === 0 && (
        <EmptyState
          title="No complaints found"
          description={isManagement ? "No resident complaints match your filters." : "You haven't raised any complaints yet."}
        />
      )}

      {data && data.items.length > 0 && (
        <div className="grid lg:grid-cols-12 gap-6 items-start">
          {/* List */}
          <div className="lg:col-span-5 space-y-3">
            {data.items.map((c) => {
              const isSelected = selectedId === c.id;
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => setSelectedId(c.id)}
                  className={`w-full text-left card-surface p-4 space-y-2 transition-colors ${
                    isSelected ? "border-deep-teal bg-sage/15" : "hover:border-deep-teal/40"
                  }`}
                >
                  <div className="flex flex-wrap items-center gap-1.5">
                    <StatusBadge tone={statusTone(c.status)} label={c.status.replace("_", " ")} />
                    <StatusBadge tone={priorityTone(c.priority)} label={c.priority} />
                    {c.is_escalated && (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-status-danger-bg text-status-danger-fg">
                        <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                        Escalated
                      </span>
                    )}
                    {c.is_demo && <DemoDataBadge />}
                  </div>
                  <p className="font-display font-semibold text-base text-deep-teal">{c.title}</p>
                  <p className="text-xs text-muted">
                    Flat {c.flat_number} · {c.category}
                    {c.assigned_staff_name ? ` · Assigned: ${c.assigned_staff_name}` : " · Unassigned"}
                  </p>
                </button>
              );
            })}
          </div>

          {/* Detail Panel */}
          <div className="lg:col-span-7">
            {!active ? (
              <Card className="p-8 text-center text-sm text-muted">
                <MessageSquare className="h-6 w-6 mx-auto mb-2 text-deep-teal/50" aria-hidden="true" />
                Select a complaint to inspect details, timeline history, and actions.
              </Card>
            ) : (
              <Card className="space-y-5">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge tone={statusTone(active.status)} label={active.status.replace("_", " ")} />
                    <StatusBadge tone={priorityTone(active.priority)} label={active.priority} />
                    <StatusBadge tone="neutral" label={active.category} />
                    {active.is_escalated && <StatusBadge tone="danger" label="Escalated past SLA" />}
                  </div>
                  <h3 className="font-display font-bold text-xl text-deep-teal">{active.title}</h3>
                  <p className="text-xs text-muted">
                    Flat {active.flat_number} · Submitted by {active.created_by_name} on {formatIST(active.created_at)}
                    {active.sla_due_at ? ` · SLA target ${formatIST(active.sla_due_at)}` : ""}
                  </p>
                  <p className="text-sm text-charcoal whitespace-pre-line pt-1 leading-relaxed">
                    {active.description}
                  </p>
                </div>

                {/* Private Photos */}
                {active.photos.length > 0 && (
                  <div className="space-y-2">
                    <h4 className="font-display font-semibold text-sm text-deep-teal">Attachments</h4>
                    <div className="flex flex-wrap gap-3">
                      {active.photos.map((p) => (
                        <a key={p.id} href={p.url} target="_blank" rel="noreferrer" className="block w-28 h-28 rounded-control overflow-hidden border border-soft-grey">
                          <img src={p.url} alt={p.original_name} className="w-full h-full object-cover" />
                        </a>
                      ))}
                    </div>
                  </div>
                )}

                {/* Management Assignment & Status Controls */}
                {isManagement && (
                  <div className="p-4 rounded-control bg-warm-ivory border border-soft-grey space-y-3">
                    <h4 className="font-display font-semibold text-sm text-deep-teal">
                      Management actions {active.assigned_staff_name ? `(Assigned: ${active.assigned_staff_name})` : ""}
                    </h4>
                    <InputField
                      label="Optional note"
                      placeholder="Add context for resident or staff..."
                      value={statusNote}
                      onChange={(e) => setStatusNote(e.target.value)}
                    />
                    <div className="flex flex-col sm:flex-row gap-2">
                      <select
                        aria-label="Assign staff member"
                        value={assignStaffId}
                        onChange={(e) => setAssignStaffId(e.target.value)}
                        className="flex-1 min-h-[42px] px-3 border border-soft-grey rounded-control bg-white text-sm"
                      >
                        <option value="">Choose staff member...</option>
                        {(staffOptionsResp?.items || []).map((s) => (
                          <option key={s.id} value={s.id}>
                            {s.full_name} ({s.staff_type})
                          </option>
                        ))}
                      </select>
                      <Button size="sm" onClick={() => handleAssign(active)}>Assign Staff</Button>
                    </div>
                    <div className="flex flex-wrap gap-2 pt-1">
                      {(active.status === "open" || active.status === "reopened") && (
                        <Button size="sm" variant="secondary" onClick={() => handleStatus(active, "in_progress")}>
                          Mark In Progress
                        </Button>
                      )}
                      {(active.status === "open" || active.status === "in_progress" || active.status === "reopened") && (
                        <Button size="sm" onClick={() => handleStatus(active, "resolved")}>
                          Mark Resolved
                        </Button>
                      )}
                      {active.status !== "closed" && (
                        <Button size="sm" variant="secondary" onClick={() => handleStatus(active, "closed")}>
                          Close
                        </Button>
                      )}
                      {(active.status === "resolved" || active.status === "closed") && (
                        <Button size="sm" variant="ghost" onClick={() => handleStatus(active, "reopened")}>
                          Reopen
                        </Button>
                      )}
                    </div>
                  </div>
                )}

                {/* Resident Close / Reopen Controls */}
                {!isManagement && (active.status === "resolved" || active.status === "closed") && (
                  <div className="p-4 rounded-control bg-warm-ivory border border-soft-grey space-y-3">
                    <h4 className="font-display font-semibold text-sm text-deep-teal">Is this issue fixed?</h4>
                    <div className="flex flex-wrap gap-2">
                      {active.status === "resolved" && (
                        <Button size="sm" onClick={() => handleStatus(active, "closed")}>
                          Confirm & Close
                        </Button>
                      )}
                      <Button size="sm" variant="secondary" onClick={() => handleStatus(active, "reopened")}>
                        Reopen Complaint
                      </Button>
                    </div>
                  </div>
                )}

                {/* History Timeline */}
                <div className="space-y-3">
                  <h4 className="font-display font-semibold text-sm text-deep-teal">Timeline history</h4>
                  <div className="divide-y divide-soft-grey border border-soft-grey rounded-control">
                    {(active.history || []).map((h) => (
                      <div key={h.id} className="p-3 text-sm space-y-0.5">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium text-deep-teal capitalize">
                            {h.event_type.replace("_", " ")}
                            {h.to_value ? ` → ${h.to_value.replace("_", " ")}` : ""}
                          </span>
                          <span className="text-xs text-muted tabular-nums">{formatIST(h.created_at)}</span>
                        </div>
                        <p className="text-xs text-muted">{h.actor_name} ({h.actor_role})</p>
                        {h.note && <p className="text-sm text-charcoal pt-0.5">{h.note}</p>}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Add Comment */}
                <form onSubmit={(e) => handleComment(e, active)} className="flex flex-col sm:flex-row gap-2">
                  <input
                    type="text"
                    placeholder="Add a comment to this timeline..."
                    value={commentText}
                    onChange={(e) => setCommentText(e.target.value)}
                    className="flex-1 min-h-[42px] px-3 border border-soft-grey rounded-control bg-white text-sm"
                  />
                  <Button type="submit" size="sm" variant="secondary">Post Comment</Button>
                </form>
              </Card>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
