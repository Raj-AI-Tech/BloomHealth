import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Download, FileSpreadsheet } from 'lucide-react';
import { API_BASE_URL, fetchReportsSummary } from '../services/apiClient';
import {
  ErrorState,
  KpiCard,
  LoadingState,
  SectionCard,
  StatusPill,
  severityToTone,
} from '../components/common/UIPrimitives';

export default function ReportsPage() {
  const [days, setDays] = useState(30);

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['reports-summary', days],
    queryFn: () => fetchReportsSummary(days),
  });

  if (isLoading) return <LoadingState message="Compiling hospital operational intelligence report..." />;
  if (isError || !data) return <ErrorState message="Failed to generate report summary." onRetry={() => refetch()} />;

  function downloadCsv(reportType: string) {
    window.open(`${API_BASE_URL}/reports/export?report_type=${reportType}&days=${days}`, '_blank');
  }

  const totalHistAdm = data.admissions.reduce((acc: number, row: { admissions: number }) => acc + row.admissions, 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-ink-mute">
            Module 9 · Operational Analytics & CSV Exports
          </span>
          <h1 className="text-3xl sm:text-4xl font-black tracking-tight text-ink mt-1">
            Reports
          </h1>
          <p className="text-sm text-ink-body mt-1">
            Persisted operational metrics, ML evaluation benchmarks, and downloadable CSV exports.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Report window days"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="px-3.5 py-2 rounded-xl border border-ink bg-canvas text-xs font-semibold"
          >
            <option value={14}>Last 14 Days</option>
            <option value={30}>Last 30 Days</option>
            <option value={90}>Last 90 Days</option>
          </select>
          <button
            type="button"
            onClick={() => downloadCsv('summary')}
            className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-3xl bg-brand-primary text-ink text-xs font-bold hover:bg-brand-active"
          >
            <Download className="w-4 h-4" aria-hidden="true" />
            Export Full Summary CSV
          </button>
        </div>
      </div>

      {/* Export Quick Tiles */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {[
          { type: 'admissions', title: 'Admissions History CSV', desc: `Daily synthetic admissions & discharges (${days}d)` },
          { type: 'beds', title: 'Bed Utilization & Forecast CSV', desc: 'Department occupancy, capacity & 24h projections' },
          { type: 'inventory', title: 'Inventory Intelligence CSV', desc: 'Stock levels, days remaining & reorder points' },
        ].map((exp) => (
          <div key={exp.type} className="bg-canvas rounded-3xl p-5 border border-[#d7dcd4] flex items-center justify-between gap-3">
            <div>
              <div className="font-bold text-sm text-ink">{exp.title}</div>
              <div className="text-xs text-ink-body mt-0.5">{exp.desc}</div>
            </div>
            <button
              type="button"
              onClick={() => downloadCsv(exp.type)}
              className="p-3 rounded-2xl bg-canvas-soft hover:bg-brand-primary text-ink transition-colors"
              aria-label={`Download ${exp.title}`}
            >
              <FileSpreadsheet className="w-5 h-5" aria-hidden="true" />
            </button>
          </div>
        ))}
      </div>

      {/* High-level Summary KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard label={`${days}d Synthetic Admissions`} value={totalHistAdm} subtext="Across 5 departments" />
        <KpiCard
          label="ML Holdout MAE"
          value={data.model_evaluation?.selected_model_metrics?.mae ?? '—'}
          subtext={`Baseline MAE: ${data.model_evaluation?.baseline_metrics?.mae ?? '—'}`}
          badge={data.model_evaluation?.beats_baseline ? 'Beats Baseline' : 'Check Model'}
          badgeTone="positive"
        />
        <KpiCard
          label="72h Shift Coverage"
          value={`${data.staffing.summary.shift_coverage_pct}%`}
          subtext={`${data.staffing.summary.total_staffing_gap} open shift slots`}
        />
        <KpiCard
          label="Open Alerts"
          value={data.alerts_summary.open}
          subtext={`${data.alerts_summary.critical_open} critical open`}
          badgeTone={data.alerts_summary.critical_open > 0 ? 'negative' : 'info'}
        />
      </div>

      {/* Recent OR-Tools & Alert Snapshot */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <SectionCard title="Department Utilization Summary" subtitle="Live operational vs 24h projected saturation">
          <div tabIndex={0} role="region" aria-labelledby="rep-bed-caption" className="table-scroll-region">
            <table className="w-full text-left border-collapse text-sm">
              <caption id="rep-bed-caption" className="sr-only">
                Department bed report
              </caption>
              <thead>
                <tr className="bg-canvas-soft text-[11px] font-bold uppercase tracking-wider text-ink-body">
                  <th scope="col" className="py-2.5 px-3">Department</th>
                  <th scope="col" className="py-2.5 px-3">Current %</th>
                  <th scope="col" className="py-2.5 px-3">24h Proj %</th>
                  <th scope="col" className="py-2.5 px-3">Risk</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-canvas-soft tabular-nums">
                {data.bed_utilization.map((d: any) => (
                  <tr key={d.department_code}>
                    <th scope="row" className="py-2.5 px-3 font-semibold text-ink">{d.department_name}</th>
                    <td className="py-2.5 px-3">{d.current_occupancy_pct}%</td>
                    <td className="py-2.5 px-3 font-bold">{d.horizons['24h'].projected_occupancy_pct}%</td>
                    <td className="py-2.5 px-3">
                      <StatusPill label={d.horizons['24h'].risk_level} tone={severityToTone(d.horizons['24h'].risk_level)} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>

        <SectionCard title="Recent Optimization Audits" subtitle="Persisted OR-Tools execution log">
          <div className="space-y-3">
            {data.optimization_runs.map((run: any) => (
              <div key={run.id} className="p-3.5 rounded-2xl bg-canvas-soft border border-[#d5dad2]">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-ink">{run.run_code} · {run.scenario_label}</span>
                  <StatusPill label={run.status} tone={severityToTone(run.status)} />
                </div>
                <p className="text-xs text-ink-body mt-1">{run.explanation}</p>
              </div>
            ))}
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
