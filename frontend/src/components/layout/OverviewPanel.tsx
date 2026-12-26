import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { apiRequest, formatIST } from "../../api/client";
import type { OverviewDTO } from "../../api/types";
import { useReducedMotion } from "../../hooks/useEnvironment";
import { Card, DemoDataBadge, EmptyState, ErrorState, LoadingState } from "../ui";

export interface QuickAction {
  label: string;
  description: string;
  to: string;
}

export function OverviewPanel({
  heading,
  subheading,
  actions,
}: {
  heading: string;
  subheading: string;
  actions: QuickAction[];
}) {
  const reducedMotion = useReducedMotion();
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["overview"],
    queryFn: () => apiRequest<OverviewDTO>("/api/v1/analytics/overview"),
  });

  if (isLoading) return <LoadingState label="Loading live dashboard metrics..." />;
  if (isError) {
    return (
      <ErrorState
        message={error instanceof Error ? error.message : "Could not load overview."}
        onRetry={() => void refetch()}
      />
    );
  }
  if (!data) return null;

  return (
    <motion.div
      initial={reducedMotion ? false : { opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="space-y-6"
    >
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h2 className="font-display font-bold text-2xl text-deep-teal">{heading}</h2>
          <p className="text-sm text-muted">{subheading}</p>
        </div>
        {data.is_demo && <DemoDataBadge />}
      </div>

      {/* Strictly at most 4 live summary KPI cards */}
      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {data.summary_cards.slice(0, 4).map((card) => (
          <Card key={card.id} className="p-5 space-y-1.5">
            <p className="text-sm font-medium text-muted">{card.label}</p>
            <p className="font-display font-bold text-2xl text-deep-teal tabular-nums">
              {card.value}
            </p>
            <p className="text-xs text-muted">{card.hint}</p>
          </Card>
        ))}
      </div>

      {/* Quick Actions */}
      <section className="space-y-3">
        <h3 className="font-display font-semibold text-lg text-deep-teal">Quick actions</h3>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {actions.map((action) => (
            <Link
              key={action.to + action.label}
              to={action.to}
              className="card-surface p-5 hover:border-deep-teal/40 transition-colors block space-y-1"
            >
              <p className="font-display font-semibold text-base text-deep-teal">{action.label}</p>
              <p className="text-sm text-muted">{action.description}</p>
            </Link>
          ))}
        </div>
      </section>

      {/* Recent Activity */}
      <section className="space-y-3">
        <h3 className="font-display font-semibold text-lg text-deep-teal">Recent activity</h3>
        {data.recent_activity.length === 0 ? (
          <EmptyState
            title="No recent activity yet"
            description="Actions such as registrations, approvals, flat updates, and alerts will appear here automatically."
          />
        ) : (
          <Card className="p-0 overflow-hidden divide-y divide-soft-grey">
            {data.recent_activity.map((item) => (
              <div key={item.id} className="px-5 py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1">
                <div>
                  <p className="font-medium text-charcoal text-sm">{item.title}</p>
                  <p className="text-sm text-muted">{item.description}</p>
                </div>
                <span className="text-xs text-muted whitespace-nowrap tabular-nums">
                  {formatIST(item.created_at)}
                </span>
              </div>
            ))}
          </Card>
        )}
      </section>
    </motion.div>
  );
}
