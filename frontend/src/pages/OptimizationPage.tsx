import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Cpu, Play, ShieldCheck } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { fetchOptimizationRuns, runOptimization } from '../services/apiClient';
import {
  ConfirmDialog,
  ErrorState,
  KpiCard,
  LoadingState,
  SectionCard,
  StatusPill,
  severityToTone,
} from '../components/common/UIPrimitives';

export default function OptimizationPage() {
  const [scenarioLabel, setScenarioLabel] = useState('72h Shift Gap Resolution');
  const [horizonDays, setHorizonDays] = useState(3);
  const [allowSlack, setAllowSlack] = useState(true);
  const [confirmApplyOpen, setConfirmApplyOpen] = useState(false);
  const queryClient = useQueryClient();

  const runsQuery = useQuery({
    queryKey: ['optimization-runs'],
    queryFn: fetchOptimizationRuns,
  });

  const runMutation = useMutation({
    mutationFn: (applyProposed: boolean) =>
      runOptimization({
        scenario_label: applyProposed ? `${scenarioLabel} (Approved)` : scenarioLabel,
        horizon_days: horizonDays,
        allow_slack: allowSlack,
        apply_proposed: applyProposed,
      }),
    onSuccess: () => {
      setConfirmApplyOpen(false);
      queryClient.invalidateQueries({ queryKey: ['optimization-runs'] });
      queryClient.invalidateQueries({ queryKey: ['staff-availability'] });
      queryClient.invalidateQueries({ queryKey: ['staff-shifts'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
    },
  });

  if (runsQuery.isLoading) return <LoadingState message="Loading OR-Tools optimization engine..." />;
  if (runsQuery.isError || !runsQuery.data) {
    return <ErrorState message="Failed to load optimization runs." onRetry={() => runsQuery.refetch()} />;
  }

  const latest = runsQuery.data.runs[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-ink-mute">
            Module 6 · Google OR-Tools CP-SAT Constrained Optimization
          </span>
          <h1 className="text-3xl sm:text-4xl font-black tracking-tight text-ink mt-1">
            Resource Optimization
          </h1>
          <p className="text-sm text-ink-body mt-1">
            Evaluates feasible staffing allocations respecting qualifications, leave status, Night-to-Morning rest rules, and weekly hour limits.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => runMutation.mutate(false)}
            disabled={runMutation.isPending}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-3xl bg-brand-primary text-ink text-sm font-bold hover:bg-brand-active disabled:opacity-60"
          >
            <Play className="w-4 h-4" aria-hidden="true" />
            {runMutation.isPending ? 'Solving CP-SAT...' : 'Run OR-Tools Optimizer'}
          </button>
          {latest && latest.result.changed_assignments.length > 0 && (
            <button
              type="button"
              onClick={() => setConfirmApplyOpen(true)}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-3xl border border-ink bg-canvas text-ink text-sm font-semibold hover:bg-canvas-soft"
            >
              <ShieldCheck className="w-4 h-4" aria-hidden="true" />
              Approve & Apply Plan
            </button>
          )}
        </div>
      </div>

      {/* Solver Configuration */}
      {runMutation.isError && (
        <div className="bg-[#fde8e8] border border-[#f5bcbc] rounded-2xl px-4 py-3 text-xs font-semibold text-semantic-negative-darkest">
          Optimization request failed. Verify backend API status or administrator session.
        </div>
      )}
      <SectionCard title="Optimization Parameters & Hard Constraints" subtitle="Hard constraints are never traded away to improve objective score">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div>
            <label htmlFor="opt-label" className="block text-xs font-semibold text-ink mb-1">
              Scenario Label
            </label>
            <input
              id="opt-label"
              type="text"
              value={scenarioLabel}
              onChange={(e) => setScenarioLabel(e.target.value)}
              className="w-full px-3.5 py-2 rounded-xl border border-ink bg-canvas text-sm"
            />
          </div>
          <div>
            <label htmlFor="opt-horizon" className="block text-xs font-semibold text-ink mb-1">
              Planning Horizon
            </label>
            <select
              id="opt-horizon"
              value={horizonDays}
              onChange={(e) => setHorizonDays(Number(e.target.value))}
              className="w-full px-3.5 py-2 rounded-xl border border-ink bg-canvas text-sm font-medium"
            >
              <option value={1}>Next 24 Hours (1 Day)</option>
              <option value={3}>Next 72 Hours (3 Days)</option>
              <option value={7}>Next 7 Days</option>
            </select>
          </div>
          <div>
            <label className="inline-flex items-center gap-2 text-xs font-semibold text-ink cursor-pointer py-2.5">
              <input
                type="checkbox"
                checked={allowSlack}
                onChange={(e) => setAllowSlack(e.target.checked)}
              />
              Allow deficit diagnostics (slack) vs strict infeasibility mode
            </label>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-2 text-xs">
          {[
            'Qualification & Role Match',
            'Leave & Availability Honored',
            'Max 1 Shift / Day',
            'Night → Morning Rest Rule',
            'Weekly Working-Hour Cap',
          ].map((c) => (
            <span key={c} className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-brand-pale text-ink-deep font-semibold">
              <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" />
              {c}
            </span>
          ))}
        </div>
      </SectionCard>

      {latest && (
        <>
          {/* Outcome KPIs */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <KpiCard
              label="Solver Status"
              value={latest.status}
              subtext={`Run ${latest.run_code}`}
              badge={latest.result.feasible ? 'Feasible' : 'Check Constraints'}
              badgeTone={severityToTone(latest.status)}
              icon={<Cpu className="w-4 h-4" aria-hidden="true" />}
              highlightDark
            />
            <KpiCard
              label="Unfilled Slots Before"
              value={latest.unfilled_before}
              subtext="Current confirmed gaps"
              badge={latest.unfilled_before > 0 ? 'Deficit' : 'None'}
              badgeTone={latest.unfilled_before > 0 ? 'warning' : 'positive'}
            />
            <KpiCard
              label="Unfilled Slots After"
              value={latest.unfilled_after}
              subtext="After OR-Tools optimization"
              badge={latest.unfilled_after === 0 ? 'Resolved' : 'Remaining Gap'}
              badgeTone={latest.unfilled_after === 0 ? 'positive' : 'negative'}
            />
            <KpiCard
              label="Proposed Adjustments"
              value={latest.reassignments_count}
              subtext="Requires human approval"
              badge={`Obj: ${latest.objective_value ?? 'N/A'}`}
              badgeTone="info"
            />
          </div>

          {/* Explanation Banner */}
          <div className="bg-canvas rounded-3xl p-5 border border-[#d7dcd4]">
            <div className="text-xs font-bold uppercase tracking-wider text-ink-mute">
              Optimization Reasoning & Audit Summary
            </div>
            <p className="text-sm font-medium text-ink mt-1.5 leading-relaxed">{latest.explanation}</p>
            {latest.result.constraint_violations.length > 0 && (
              <ul className="mt-3 space-y-1 text-xs text-semantic-negative-darkest bg-[#fde8e8] p-3.5 rounded-2xl">
                {latest.result.constraint_violations.map((v, idx) => (
                  <li key={idx}>• {v}</li>
                ))}
              </ul>
            )}
          </div>

          {/* Side-by-Side Comparison Chart & Proposed Assignments */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <SectionCard
              className="xl:col-span-6"
              title="Current vs Proposed Shift Coverage"
              subtitle="Side-by-side filled slots per department"
            >
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={latest.result.department_comparison} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e8ebe6" />
                    <XAxis dataKey="department_code" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip contentStyle={{ borderRadius: '14px', fontSize: '12px' }} />
                    <Legend wrapperStyle={{ fontSize: '12px' }} />
                    <Bar dataKey="before_assigned" name="Before (Current)" fill="#868685" radius={[8, 8, 0, 0]} />
                    <Bar dataKey="after_assigned" name="After (Proposed)" fill="#9fe870" radius={[8, 8, 0, 0]} />
                    <Bar dataKey="required" name="Required Slots" fill="#0e0f0c" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </SectionCard>

            <SectionCard
              className="xl:col-span-6"
              title={`Proposed Assignment Changes (${latest.result.changed_assignments.length})`}
              subtitle="Only qualified, rested staff within weekly hour caps"
            >
              {latest.result.changed_assignments.length === 0 ? (
                <p className="text-sm text-ink-body">No reassignments needed or no feasible additions available.</p>
              ) : (
                <div tabIndex={0} role="region" aria-labelledby="opt-changes-caption" className="table-scroll-region max-h-64 overflow-y-auto">
                  <table className="w-full text-left border-collapse text-sm">
                    <caption id="opt-changes-caption" className="sr-only">
                      Proposed OR-Tools assignment changes
                    </caption>
                    <thead>
                      <tr className="bg-canvas-soft text-[11px] font-bold uppercase tracking-wider text-ink-body">
                        <th scope="col" className="py-2 px-3">Staff</th>
                        <th scope="col" className="py-2 px-3">Target Shift</th>
                        <th scope="col" className="py-2 px-3">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-canvas-soft">
                      {latest.result.changed_assignments.map((ch, idx) => (
                        <tr key={`${ch.staff_id}-${ch.shift_id}-${idx}`}>
                          <th scope="row" className="py-2 px-3 font-semibold text-ink text-xs">
                            {ch.staff_name}
                            <span className="block font-normal text-ink-mute">
                              {ch.home_department} · {ch.qualification}
                            </span>
                          </th>
                          <td className="py-2 px-3 text-xs">
                            {ch.department_code} · {ch.shift_type} ({ch.shift_date})
                          </td>
                          <td className="py-2 px-3">
                            <StatusPill label={ch.change_type} tone={ch.change_type.includes('Cross') ? 'info' : 'positive'} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </SectionCard>
          </div>
        </>
      )}

      <ConfirmDialog
        open={confirmApplyOpen}
        title="Approve & Apply Proposed Shift Assignments?"
        description="This confirms administrator authorization to write the proposed OR-Tools shift assignments to the operational schedule and recalculate staffing alerts."
        confirmLabel={runMutation.isPending ? 'Applying...' : 'Approve & Apply'}
        onConfirm={() => runMutation.mutate(true)}
        onClose={() => setConfirmApplyOpen(false)}
      />
    </div>
  );
}
