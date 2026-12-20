import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { BrainCircuit, RefreshCw, TrendingUp } from 'lucide-react';
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  fetchAdmissionForecast,
  fetchAdmissionHistory,
  getApiErrorMessage,
  refreshAdmissionForecast,
} from '../services/apiClient';
import {
  ErrorState,
  KpiCard,
  LoadingState,
  SectionCard,
  StatusPill,
} from '../components/common/UIPrimitives';

const DEPT_OPTIONS = [
  { code: 'ALL', label: 'All Departments' },
  { code: 'GEN_MED', label: 'General Medicine' },
  { code: 'EMERG', label: 'Emergency' },
  { code: 'SURG', label: 'Surgery' },
  { code: 'PEDS', label: 'Pediatrics' },
  { code: 'ORTHO', label: 'Orthopedics' },
];

export default function ForecastsPage() {
  const [department, setDepartment] = useState('ALL');
  const [horizonHours, setHorizonHours] = useState(72);
  const [showHistory, setShowHistory] = useState(true);
  const queryClient = useQueryClient();

  const histQuery = useQuery({
    queryKey: ['admission-history', department],
    queryFn: () => fetchAdmissionHistory(department, 45),
  });

  const fcQuery = useQuery({
    queryKey: ['admission-forecast', department, horizonHours],
    queryFn: () => fetchAdmissionForecast(department, horizonHours),
  });

  const refreshMutation = useMutation({
    mutationFn: (retrain: boolean) => refreshAdmissionForecast(retrain),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admission-forecast'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      queryClient.invalidateQueries({ queryKey: ['bed-forecast'] });
    },
  });

  if (histQuery.isLoading || fcQuery.isLoading) {
    return <LoadingState message="Loading Scikit-learn admission forecasting pipeline..." />;
  }
  if (histQuery.isError || fcQuery.isError || !histQuery.data || !fcQuery.data) {
    return <ErrorState message="Failed to load admission forecasts." onRetry={() => fcQuery.refetch()} />;
  }

  const evalData = fcQuery.data.evaluation;
  const horizonSummary = fcQuery.data.horizon_summary;

  // Build combined chart series matching selected department filter
  const histSeries = showHistory
    ? histQuery.data.daily_totals.slice(-28).map((d) => ({
        date: d.date,
        actual: d.admissions,
        predicted: null as number | null,
        uncertainty_band: null as [number, number] | null,
        baseline: null as number | null,
      }))
    : [];

  const fcSeries = horizonSummary.map((f) => ({
    date: f.forecast_date,
    actual: null as number | null,
    predicted: f.predicted_admissions,
    uncertainty_band: [f.lower_bound, f.upper_bound] as [number, number],
    baseline: f.baseline_prediction,
  }));

  const chartData = [...histSeries, ...fcSeries];

  const h24 = horizonSummary.find((h) => h.horizon_hours === 24);
  const h48 = horizonSummary.find((h) => h.horizon_hours === 48);
  const h72 = horizonSummary.find((h) => h.horizon_hours === 72);

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-ink-mute">
            Module 2 · Scikit-Learn Time-Series Forecasting
          </span>
          <h1 className="text-3xl sm:text-4xl font-black tracking-tight text-ink mt-1">
            Admission Forecasts
          </h1>
          <p className="text-sm text-ink-body mt-1 max-w-3xl">
            {fcQuery.data.forecast_note}
          </p>
        </div>

        <button
          type="button"
          onClick={() => refreshMutation.mutate(false)}
          disabled={refreshMutation.isPending}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-3xl bg-brand-primary text-ink text-sm font-bold hover:bg-brand-active disabled:opacity-60"
        >
          <RefreshCw className={`w-4 h-4 ${refreshMutation.isPending ? 'animate-spin' : ''}`} aria-hidden="true" />
          {refreshMutation.isPending ? 'Running Inference...' : 'Refresh ML Forecast'}
        </button>
      </div>

      {refreshMutation.isError && (
        <div role="alert" className="rounded-2xl border border-status-critical/40 bg-red-50 px-4 py-3 text-sm text-red-800 font-medium">
          {getApiErrorMessage(refreshMutation.error, 'Failed to refresh ML forecast.')}
        </div>
      )}
      {refreshMutation.isSuccess && (
        <div role="status" className="rounded-2xl border border-brand-neutral bg-brand-pale px-4 py-2.5 text-xs text-ink-deep font-semibold">
          ML admission forecast refreshed with latest operational context.
        </div>
      )}

      {/* Filters */}
      <div className="bg-canvas rounded-3xl p-4 border border-[#d7dcd4] flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-2">
          {DEPT_OPTIONS.map((opt) => (
            <button
              key={opt.code}
              type="button"
              onClick={() => setDepartment(opt.code)}
              className={`px-4 py-2 rounded-full text-xs font-semibold transition-colors ${
                department === opt.code
                  ? 'bg-ink text-brand-primary'
                  : 'bg-canvas-soft text-ink-body hover:text-ink'
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-3">
          <label className="inline-flex items-center gap-2 text-xs font-semibold text-ink cursor-pointer">
            <input
              type="checkbox"
              checked={showHistory}
              onChange={(e) => setShowHistory(e.target.checked)}
              className="rounded border-ink"
            />
            Show 28d History
          </label>
          <select
            aria-label="Forecast Horizon"
            value={horizonHours}
            onChange={(e) => setHorizonHours(Number(e.target.value))}
            className="px-3.5 py-2 rounded-xl border border-ink bg-canvas text-xs font-semibold"
          >
            <option value={24}>Next 24 Hours</option>
            <option value={48}>Next 48 Hours</option>
            <option value={72}>Next 72 Hours</option>
          </select>
        </div>
      </div>

      {/* Horizon Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <KpiCard
          label="Next 24 Hours"
          value={h24 ? h24.predicted_admissions : '—'}
          subtext={h24 ? `Interval: ${h24.lower_bound} – ${h24.upper_bound} (${h24.forecast_date})` : ''}
          badge={h24 ? `Baseline: ${h24.baseline_prediction}` : undefined}
          badgeTone="lime"
          icon={<TrendingUp className="w-4 h-4" aria-hidden="true" />}
        />
        <KpiCard
          label="Next 48 Hours"
          value={h48 ? h48.predicted_admissions : '—'}
          subtext={h48 ? `Interval: ${h48.lower_bound} – ${h48.upper_bound} (${h48.forecast_date})` : ''}
          badge={h48 ? `Baseline: ${h48.baseline_prediction}` : undefined}
          badgeTone="info"
        />
        <KpiCard
          label="Next 72 Hours"
          value={h72 ? h72.predicted_admissions : '—'}
          subtext={h72 ? `Interval: ${h72.lower_bound} – ${h72.upper_bound} (${h72.forecast_date})` : ''}
          badge={h72 ? `Baseline: ${h72.baseline_prediction}` : undefined}
          badgeTone="neutral"
        />
      </div>

      {/* Main Forecast Chart with Uncertainty Band */}
      <SectionCard
        title="Forecast Trajectory & Prediction Intervals"
        subtitle="Solid black: actual synthetic history · Dashed green: ML forecast · Shaded band: 80% empirical holdout interval"
      >
        <div className="h-80 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={chartData} margin={{ top: 10, right: 16, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e8ebe6" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#454745' }} tickFormatter={(v) => String(v).slice(5)} />
              <YAxis tick={{ fontSize: 11, fill: '#454745' }} />
              <Tooltip contentStyle={{ borderRadius: '16px', border: '1px solid #d5dad2', fontSize: '12px' }} />
              <Area type="monotone" dataKey="uncertainty_band" stroke="none" fill="#9fe870" fillOpacity={0.35} name="80% Interval" />
              <Line type="monotone" dataKey="actual" stroke="#0e0f0c" strokeWidth={2.5} dot={{ r: 3 }} name="Historical Actual" connectNulls={false} />
              <Line type="monotone" dataKey="predicted" stroke="#2ead4b" strokeWidth={3} strokeDasharray="6 4" dot={{ r: 4, fill: '#9fe870', stroke: '#0e0f0c' }} name="ML Forecast" connectNulls={false} />
              <Line type="monotone" dataKey="baseline" stroke="#868685" strokeWidth={1.8} strokeDasharray="2 3" dot={false} name="Seasonal Baseline" connectNulls={false} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </SectionCard>

      {/* Honest Chronological Model Evaluation + Department Forecast Table */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <SectionCard
          className="xl:col-span-5"
          title="Honest ML Model Evaluation"
          subtitle={evalData?.split_strategy || 'Chronological time-ordered split'}
          action={
            <StatusPill
              label={evalData?.beats_baseline ? 'Beats Seasonal Baseline' : 'Below Baseline'}
              tone={evalData?.beats_baseline ? 'positive' : 'warning'}
            />
          }
        >
          {evalData ? (
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div className="p-4 rounded-2xl bg-brand-pale border border-brand-neutral">
                  <div className="text-[11px] font-bold uppercase text-ink-deep">Selected Model MAE</div>
                  <div className="text-2xl font-black text-ink mt-1 tabular-nums">
                    {evalData.selected_model_metrics.mae}
                  </div>
                  <div className="text-xs text-ink-body mt-0.5">
                    {evalData.model_name} ({evalData.model_version})
                  </div>
                </div>
                <div className="p-4 rounded-2xl bg-canvas-soft border border-[#d5dad2]">
                  <div className="text-[11px] font-bold uppercase text-ink-mute">Baseline MAE</div>
                  <div className="text-2xl font-black text-ink mt-1 tabular-nums">
                    {evalData.baseline_metrics.mae}
                  </div>
                  <div className="text-xs text-ink-body mt-0.5">
                    Improvement: {evalData.mae_improvement_vs_baseline_pct}%
                  </div>
                </div>
              </div>

              <div className="text-xs text-ink-body space-y-1 bg-canvas-soft/60 p-3.5 rounded-2xl">
                <div className="flex items-center gap-1.5 font-semibold text-ink">
                  <BrainCircuit className="w-4 h-4" aria-hidden="true" />
                  Candidate Comparison (Holdout {evalData.holdout_days} days, split {evalData.split_date})
                </div>
                {Object.entries(evalData.candidate_models).map(([name, m]) => (
                  <div key={name} className="flex justify-between tabular-nums">
                    <span>{name}</span>
                    <span className="font-semibold">
                      MAE {m.mae} · RMSE {m.rmse}
                    </span>
                  </div>
                ))}
              </div>

              <div className="h-44 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={evalData.holdout_comparison} margin={{ top: 5, right: 8, left: -18, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e8ebe6" />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} tickFormatter={(v) => String(v).slice(5)} />
                    <YAxis tick={{ fontSize: 10 }} />
                    <Tooltip contentStyle={{ borderRadius: '12px', fontSize: '11px' }} />
                    <Line type="monotone" dataKey="actual" stroke="#0e0f0c" strokeWidth={2} dot={false} name="Holdout Actual" />
                    <Line type="monotone" dataKey="predicted" stroke="#2ead4b" strokeWidth={2} strokeDasharray="4 3" dot={false} name="Model Pred" />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </div>
          ) : (
            <p className="text-sm text-ink-body">Evaluation report unavailable.</p>
          )}
        </SectionCard>

        <SectionCard
          className="xl:col-span-7"
          title="Department-Wise Forecast Breakdown"
          subtitle="Granular predictions with uncertainty intervals and 14-day historical context"
        >
          <div tabIndex={0} role="region" aria-labelledby="fc-table-caption" className="table-scroll-region">
            <table className="w-full text-left border-collapse text-sm">
              <caption id="fc-table-caption" className="sr-only">
                Department-wise admission forecasts
              </caption>
              <thead>
                <tr className="bg-canvas-soft text-[11px] font-bold uppercase tracking-wider text-ink-body">
                  <th scope="col" className="py-3 px-3 rounded-l-xl">Horizon</th>
                  <th scope="col" className="py-3 px-3">Department</th>
                  <th scope="col" className="py-3 px-3">Predicted</th>
                  <th scope="col" className="py-3 px-3">80% Range</th>
                  <th scope="col" className="py-3 px-3">14d Hist Avg</th>
                  <th scope="col" className="py-3 px-3 rounded-r-xl">Baseline</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-canvas-soft tabular-nums">
                {fcQuery.data.forecasts.map((f) => (
                  <tr key={f.id} className="hover:bg-canvas-soft/40">
                    <td className="py-2.5 px-3 font-semibold text-ink">
                      +{f.horizon_hours}h <span className="text-xs text-ink-mute font-normal">({f.forecast_date.slice(5)})</span>
                    </td>
                    <th scope="row" className="py-2.5 px-3 font-medium text-ink">
                      {f.department_name}
                    </th>
                    <td className="py-2.5 px-3 font-black text-ink">{f.predicted_admissions}</td>
                    <td className="py-2.5 px-3 text-ink-body">
                      {f.lower_bound} – {f.upper_bound}
                    </td>
                    <td className="py-2.5 px-3 text-ink-body">{f.historical_avg}</td>
                    <td className="py-2.5 px-3 text-ink-mute">{f.baseline_prediction}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
