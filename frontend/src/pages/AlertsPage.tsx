import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, CheckCheck, Eye, X } from 'lucide-react';
import {
  fetchAlerts,
  fetchRecommendations,
  getApiErrorMessage,
  submitRecommendationDecision,
  updateAlertStatus,
} from '../services/apiClient';
import type { RecommendationItem } from '../types/api';
import {
  ConfirmDialog,
  ErrorState,
  LoadingState,
  SectionCard,
  StatusPill,
  severityToTone,
} from '../components/common/UIPrimitives';

export default function AlertsPage() {
  const [alertStatusFilter, setAlertStatusFilter] = useState('ALL');
  const [selectedRec, setSelectedRec] = useState<RecommendationItem | null>(null);
  const [pendingDecision, setPendingDecision] = useState<'Approved' | 'Rejected' | 'Resolved'>('Approved');
  const [explanation, setExplanation] = useState('');
  const queryClient = useQueryClient();

  const alertsQuery = useQuery({
    queryKey: ['alerts', alertStatusFilter],
    queryFn: () => fetchAlerts('ALL', 'ALL', alertStatusFilter),
  });

  const recsQuery = useQuery({
    queryKey: ['recommendations'],
    queryFn: () => fetchRecommendations('ALL', 'ALL'),
  });

  const alertMutation = useMutation({
    mutationFn: ({ id, status }: { id: number; status: 'Open' | 'Reviewed' | 'Resolved' }) =>
      updateAlertStatus(id, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-shell-badge'] });
    },
  });

  const decisionMutation = useMutation({
    mutationFn: ({
      id,
      decision,
      reason,
    }: {
      id: number;
      decision: 'Approved' | 'Rejected' | 'Resolved';
      reason: string;
    }) => submitRecommendationDecision(id, decision, reason),
    onSuccess: () => {
      setSelectedRec(null);
      setExplanation('');
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
    },
  });

  if (alertsQuery.isLoading || recsQuery.isLoading) {
    return <LoadingState message="Loading operational alerts and explainable recommendations..." />;
  }
  if (alertsQuery.isError || recsQuery.isError || !alertsQuery.data || !recsQuery.data) {
    return <ErrorState message="Failed to load alerts & recommendations." onRetry={() => alertsQuery.refetch()} />;
  }

  function openDecisionModal(rec: RecommendationItem, decision: 'Approved' | 'Rejected' | 'Resolved') {
    setSelectedRec(rec);
    setPendingDecision(decision);
    setExplanation('');
  }

  return (
    <div className="space-y-6">
      <div>
        <span className="text-xs font-bold uppercase tracking-wider text-ink-mute">
          Modules 7 & 9 · Explainable Recommendations & Alert Center
        </span>
        <h1 className="text-3xl sm:text-4xl font-black tracking-tight text-ink mt-1">
          Alerts & Recommendations
        </h1>
        <p className="text-sm text-ink-body mt-1">{recsQuery.data.human_review_notice}</p>
      </div>

      {(alertMutation.isError || decisionMutation.isError) && (
        <div role="alert" className="rounded-2xl border border-status-critical/40 bg-red-50 px-4 py-3 text-sm text-red-800 font-medium">
          {getApiErrorMessage(
            alertMutation.error || decisionMutation.error,
            'Action failed. Please verify connection or administrator permissions.'
          )}
        </div>
      )}

      {/* Two-Column Insights + Recommendations Split (inspired by image copy 5) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Left 5 Cols: Operational Alerts Center */}
        <SectionCard
          className="xl:col-span-5"
          title={`Operational Alerts (${alertsQuery.data.alerts.length})`}
          subtitle={`Open: ${alertsQuery.data.summary.open ?? 0} · Critical: ${alertsQuery.data.summary.critical_open ?? 0}`}
          action={
            <select
              aria-label="Filter alerts by status"
              value={alertStatusFilter}
              onChange={(e) => setAlertStatusFilter(e.target.value)}
              className="px-3 py-1.5 rounded-xl border border-ink bg-canvas text-xs font-semibold"
            >
              <option value="ALL">All Statuses</option>
              <option value="Open">Open</option>
              <option value="Reviewed">Reviewed</option>
              <option value="Resolved">Resolved</option>
            </select>
          }
        >
          <div className="space-y-3 max-h-[760px] overflow-y-auto pr-1">
            {alertsQuery.data.alerts.map((al) => (
              <div key={al.id} className="p-4 rounded-2xl bg-canvas-soft/75 border border-[#d5dad2] space-y-2">
                <div className="flex items-center justify-between gap-2 flex-wrap">
                  <div className="flex items-center gap-1.5">
                    <StatusPill label={al.severity} tone={severityToTone(al.severity)} />
                    <StatusPill label={al.category} tone="neutral" />
                  </div>
                  <StatusPill label={al.status} tone={severityToTone(al.status)} />
                </div>
                <div className="text-sm font-bold text-ink">{al.title}</div>
                <p className="text-xs text-ink-body leading-relaxed">{al.description}</p>
                <div className="flex items-center justify-between pt-1 text-[11px] text-ink-mute">
                  <span>{al.source_module} · {al.department_name}</span>
                  <div className="flex items-center gap-1.5">
                    {al.status === 'Open' && (
                      <button
                        type="button"
                        onClick={() => alertMutation.mutate({ id: al.id, status: 'Reviewed' })}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-canvas border border-ink text-ink font-semibold hover:bg-canvas-soft"
                      >
                        <Eye className="w-3 h-3" aria-hidden="true" />
                        Review
                      </button>
                    )}
                    {al.status !== 'Resolved' && (
                      <button
                        type="button"
                        onClick={() => alertMutation.mutate({ id: al.id, status: 'Resolved' })}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-brand-primary text-ink font-bold hover:bg-brand-active"
                      >
                        <CheckCheck className="w-3 h-3" aria-hidden="true" />
                        Resolve
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </SectionCard>

        {/* Right 7 Cols: Explainable Recommendations & Audit History */}
        <div className="xl:col-span-7 space-y-5">
          <SectionCard
            title="Explainable Recommendations"
            subtitle="Transparent evidence, exact calculation, suggested action, and human approval workflow"
          >
            <div className="space-y-4">
              {recsQuery.data.recommendations.map((rec) => (
                <article key={rec.id} className="p-5 rounded-3xl bg-canvas-soft/60 border border-[#d5dad2] space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono font-bold text-ink-mute">{rec.recommendation_code}</span>
                      <StatusPill label={rec.severity} tone={severityToTone(rec.severity)} />
                      <StatusPill label={rec.department_name} tone="neutral" />
                    </div>
                    <StatusPill label={rec.decision_status} tone={severityToTone(rec.decision_status)} />
                  </div>

                  <h3 className="text-base font-bold text-ink">{rec.title}</h3>
                  <p className="text-xs text-ink-body">{rec.problem_description}</p>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                    <div className="p-3 rounded-2xl bg-canvas border border-[#d5dad2]">
                      <div className="font-bold uppercase tracking-wider text-[10px] text-ink-mute mb-1">
                        Supporting Calculation
                      </div>
                      <p className="font-mono text-ink leading-relaxed">{rec.calculation_detail}</p>
                    </div>
                    <div className="p-3 rounded-2xl bg-brand-pale/60 border border-brand-neutral">
                      <div className="font-bold uppercase tracking-wider text-[10px] text-ink-deep mb-1">
                        Suggested Action & Expected Effect
                      </div>
                      <p className="text-ink leading-relaxed">{rec.suggested_action}</p>
                      <p className="text-ink-deep font-semibold mt-1">{rec.expected_effect}</p>
                    </div>
                  </div>

                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-1">
                    <span className="text-[11px] text-ink-mute">{rec.confidence_note}</span>
                    <div className="flex flex-wrap items-center gap-2 shrink-0">
                      <button
                        type="button"
                        onClick={() => openDecisionModal(rec, 'Approved')}
                        className="inline-flex items-center gap-1 px-4 py-1.5 rounded-3xl bg-brand-primary text-ink text-xs font-bold hover:bg-brand-active"
                      >
                        <Check className="w-3.5 h-3.5" aria-hidden="true" />
                        Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => openDecisionModal(rec, 'Rejected')}
                        className="inline-flex items-center gap-1 px-4 py-1.5 rounded-3xl bg-canvas border border-ink text-ink text-xs font-semibold hover:bg-canvas-soft"
                      >
                        <X className="w-3.5 h-3.5" aria-hidden="true" />
                        Reject
                      </button>
                      <button
                        type="button"
                        onClick={() => openDecisionModal(rec, 'Resolved')}
                        className="px-3.5 py-1.5 rounded-3xl bg-ink text-brand-primary text-xs font-semibold hover:opacity-90"
                      >
                        Mark Resolved
                      </button>
                    </div>
                  </div>

                  {rec.decisions.length > 0 && (
                    <div className="pt-2 border-t border-[#d5dad2] text-xs space-y-1">
                      {rec.decisions.slice(0, 2).map((d) => (
                        <div key={d.id} className="text-ink-body">
                          <strong>{d.decision}</strong> by {d.reviewer_name} ({new Date(d.decided_at).toLocaleString()})
                          {d.explanation ? ` — "${d.explanation}"` : ''}
                        </div>
                      ))}
                    </div>
                  )}
                </article>
              ))}
            </div>
          </SectionCard>

          <SectionCard
            title="Administrator Decision Audit Trail"
            subtitle="Chronological log of human review decisions"
          >
            {recsQuery.data.decision_history.length === 0 ? (
              <p className="text-xs text-ink-body">No decisions recorded yet. Approve, reject, or resolve a recommendation above to record an audit entry.</p>
            ) : (
              <ul className="space-y-2.5 text-xs">
                {recsQuery.data.decision_history.map((d) => (
                  <li key={d.id} className="p-3 rounded-2xl bg-canvas-soft border border-[#d5dad2] flex items-start justify-between gap-3">
                    <div>
                      <span className="font-bold text-ink">{d.decision}</span> · {d.reviewer_name}
                      {d.explanation && <p className="text-ink-body mt-0.5">"{d.explanation}"</p>}
                    </div>
                    <span className="text-[11px] text-ink-mute shrink-0">
                      {new Date(d.decided_at).toLocaleString()}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </SectionCard>
        </div>
      </div>

      {/* Decision Confirmation Modal */}
      <ConfirmDialog
        open={Boolean(selectedRec)}
        title={selectedRec ? `${pendingDecision} ${selectedRec.recommendation_code}` : 'Record Decision'}
        description={
          selectedRec
            ? `Recording "${pendingDecision}" for: ${selectedRec.title}. This creates an immutable administrative audit entry without claiming automatic physical execution.`
            : ''
        }
        confirmLabel={decisionMutation.isPending ? 'Recording...' : `Confirm ${pendingDecision}`}
        tone={pendingDecision === 'Rejected' ? 'danger' : 'primary'}
        onConfirm={() => {
          if (selectedRec) {
            decisionMutation.mutate({
              id: selectedRec.id,
              decision: pendingDecision,
              reason: explanation,
            });
          }
        }}
        onClose={() => setSelectedRec(null)}
      >
        <div>
          <label htmlFor="decision-reason" className="block text-xs font-semibold text-ink mb-1">
            Administrator Explanation / Notes
          </label>
          <textarea
            id="decision-reason"
            rows={3}
            value={explanation}
            onChange={(e) => setExplanation(e.target.value)}
            placeholder="Document operational rationale for audit trail..."
            className="w-full px-3 py-2 rounded-xl border border-ink bg-canvas text-sm"
          />
        </div>
      </ConfirmDialog>
    </div>
  );
}
