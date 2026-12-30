import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Archive, Check, Pin, Plus, Search } from "lucide-react";
import { apiRequest, ApiError, formatIST } from "../../api/client";
import type { NoticeDTO } from "../../api/types";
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

const CATEGORIES = ["general", "maintenance", "security", "event", "billing", "emergency"];
const PRIORITIES = ["low", "normal", "high", "urgent"] as const;

function priorityTone(priority: string) {
  if (priority === "urgent") return "danger" as const;
  if (priority === "high") return "warning" as const;
  if (priority === "normal") return "info" as const;
  return "neutral" as const;
}

export function NoticesBoard({ isManagement }: { isManagement: boolean }) {
  const qc = useQueryClient();
  const [categoryFilter, setCategoryFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [search, setSearch] = useState("");
  const [includeExpired, setIncludeExpired] = useState(false);
  const [showCreate, setShowCreate] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState({
    title: "",
    body: "",
    category: "general",
    priority: "normal",
    is_pinned: false,
    expires_at: "",
  });

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["notices", categoryFilter, priorityFilter, search, includeExpired],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (categoryFilter) qs.set("category", categoryFilter);
      if (priorityFilter) qs.set("priority", priorityFilter);
      if (search.trim()) qs.set("q", search.trim());
      if (isManagement && includeExpired) qs.set("include_expired", "true");
      const query = qs.toString();
      return apiRequest<{ items: NoticeDTO[] }>(`/api/v1/notices${query ? `?${query}` : ""}`);
    },
  });

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setErrMsg(null);
    setFeedback(null);
    setSubmitting(true);
    try {
      await apiRequest("/api/v1/notices", {
        method: "POST",
        json: {
          title: form.title,
          body: form.body,
          category: form.category,
          priority: form.priority,
          is_pinned: form.is_pinned,
          expires_at: form.expires_at ? new Date(form.expires_at).toISOString() : null,
        },
      });
      setForm({ title: "", body: "", category: "general", priority: "normal", is_pinned: false, expires_at: "" });
      setShowCreate(false);
      setFeedback("Notice published and residents/security notified.");
      await qc.invalidateQueries({ queryKey: ["notices"] });
      await qc.invalidateQueries({ queryKey: ["overview"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not publish notice.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleTogglePin = async (n: NoticeDTO) => {
    setErrMsg(null);
    try {
      await apiRequest(`/api/v1/notices/${n.id}`, {
        method: "PATCH",
        json: { is_pinned: !n.is_pinned },
      });
      await qc.invalidateQueries({ queryKey: ["notices"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not update pin state.");
    }
  };

  const handleArchive = async (n: NoticeDTO) => {
    setErrMsg(null);
    try {
      await apiRequest(`/api/v1/notices/${n.id}`, { method: "DELETE" });
      setFeedback(`Archived notice "${n.title}".`);
      await qc.invalidateQueries({ queryKey: ["notices"] });
      await qc.invalidateQueries({ queryKey: ["overview"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not archive notice.");
    }
  };

  const handleMarkRead = async (n: NoticeDTO) => {
    setErrMsg(null);
    try {
      await apiRequest(`/api/v1/notices/${n.id}/read`, { method: "POST" });
      await qc.invalidateQueries({ queryKey: ["notices"] });
      await qc.invalidateQueries({ queryKey: ["overview"] });
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : "Could not mark notice as read.");
    }
  };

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

      {/* Header Actions & Filters */}
      <Card className="p-4 space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="relative flex-1 max-w-md">
            <Search className="h-4 w-4 text-muted absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
            <input
              type="search"
              placeholder="Search notices..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full min-h-[42px] pl-9 pr-3 py-1.5 border border-soft-grey rounded-control bg-white text-sm"
            />
          </div>
          {isManagement && (
            <Button size="sm" onClick={() => setShowCreate((v) => !v)}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              <span>{showCreate ? "Close Form" : "Post Notice"}</span>
            </Button>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2.5 text-sm">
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
          <select
            aria-label="Filter by priority"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="min-h-[38px] px-3 border border-soft-grey rounded-control bg-white text-sm capitalize"
          >
            <option value="">All priorities</option>
            {PRIORITIES.map((p) => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>
          {isManagement && (
            <label className="inline-flex items-center gap-2 text-sm text-charcoal ml-1">
              <input
                type="checkbox"
                checked={includeExpired}
                onChange={(e) => setIncludeExpired(e.target.checked)}
                className="rounded border-soft-grey text-deep-teal"
              />
              <span>Show expired / archived</span>
            </label>
          )}
        </div>
      </Card>

      {/* Management Create Notice Form */}
      {isManagement && showCreate && (
        <Card className="border-deep-teal/30 space-y-4">
          <h2 className="font-display font-semibold text-lg text-deep-teal">Publish a community notice</h2>
          <form onSubmit={handleCreate} className="space-y-4">
            <InputField
              label="Title"
              required
              minLength={3}
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
            <div className="space-y-1.5">
              <label htmlFor="notice-body" className="block text-sm font-medium text-deep-teal">Message</label>
              <textarea
                id="notice-body"
                required
                minLength={5}
                rows={4}
                value={form.body}
                onChange={(e) => setForm({ ...form, body: e.target.value })}
                className="w-full px-3.5 py-2.5 text-base bg-white border border-soft-grey rounded-control focus:outline-none focus:ring-2 focus:ring-deep-teal/30 focus:border-deep-teal"
              />
            </div>
            <div className="grid sm:grid-cols-3 gap-4">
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
              <InputField
                label="Expires at (optional)"
                type="datetime-local"
                value={form.expires_at}
                onChange={(e) => setForm({ ...form, expires_at: e.target.value })}
              />
            </div>
            <label className="inline-flex items-center gap-2 text-sm text-deep-teal font-medium">
              <input
                type="checkbox"
                checked={form.is_pinned}
                onChange={(e) => setForm({ ...form, is_pinned: e.target.checked })}
              />
              <span>Pin this notice to the top</span>
            </label>
            <div className="flex flex-wrap gap-3">
              <Button type="submit" loading={submitting}>Publish Notice</Button>
              <Button type="button" variant="ghost" onClick={() => setShowCreate(false)}>Cancel</Button>
            </div>
          </form>
        </Card>
      )}

      {isLoading && <LoadingState label="Loading notices..." />}
      {isError && <ErrorState message={error instanceof Error ? error.message : "Could not load notices."} onRetry={() => void refetch()} />}
      {data && data.items.length === 0 && (
        <EmptyState
          title="No notices found"
          description={isManagement ? "Post your first community announcement above." : "There are no active announcements matching your filter."}
        />
      )}

      {data && data.items.length > 0 && (
        <div className="space-y-4">
          {data.items.map((n) => (
            <Card key={n.id} className={`space-y-3 ${n.is_pinned ? "border-deep-teal/40" : ""} ${!n.is_active || n.is_expired ? "opacity-75" : ""}`}>
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    {n.is_pinned && <StatusBadge tone="success" label="Pinned" />}
                    <StatusBadge tone={priorityTone(n.priority)} label={n.priority} />
                    <StatusBadge tone="neutral" label={n.category} />
                    {n.is_demo && <DemoDataBadge />}
                    {!n.is_active && <StatusBadge tone="neutral" label="Archived" />}
                    {n.is_expired && <StatusBadge tone="warning" label="Expired" />}
                  </div>
                  <h3 className="font-display font-bold text-lg text-deep-teal">{n.title}</h3>
                </div>
                <span className="text-xs text-muted whitespace-nowrap tabular-nums">
                  {formatIST(n.created_at)}
                </span>
              </div>

              <p className="text-sm text-charcoal whitespace-pre-line leading-relaxed">{n.body}</p>

              <div className="pt-2 border-t border-soft-grey flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-muted">
                <span>
                  Posted by {n.author_name}
                  {n.expires_at ? ` · Expires ${formatIST(n.expires_at)}` : ""}
                  {isManagement && typeof n.read_count === "number" ? ` · ${n.read_count} read` : ""}
                </span>
                <div className="flex flex-wrap items-center gap-2">
                  {!n.is_read ? (
                    <Button size="sm" variant="secondary" onClick={() => handleMarkRead(n)}>
                      <Check className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Mark read</span>
                    </Button>
                  ) : (
                    <StatusBadge tone="success" label="Read" />
                  )}
                  {isManagement && n.is_active && (
                    <>
                      <Button size="sm" variant="ghost" onClick={() => handleTogglePin(n)}>
                        <Pin className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>{n.is_pinned ? "Unpin" : "Pin"}</span>
                      </Button>
                      <Button size="sm" variant="danger" onClick={() => handleArchive(n)}>
                        <Archive className="h-3.5 w-3.5" aria-hidden="true" />
                        <span>Archive</span>
                      </Button>
                    </>
                  )}
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
