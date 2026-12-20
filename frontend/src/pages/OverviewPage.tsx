import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BedDouble,
  BellRing,
  Package,
  TrendingUp,
  Users,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { fetchDashboard } from '../services/apiClient';
import {
  ErrorState,
  KpiCard,
  LoadingState,
  SectionCard,
  StatusPill,
  severityToTone,
} from '../components/common/UIPrimitives';

export default function OverviewPage() {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['dashboard-overview'],
    queryFn: fetchDashboard,
  });

  if (isLoading) return <LoadingState message="Loading BloomHealth Command Center..." />;
  if (isError || !data) {
    return (
      <ErrorState
        message="Unable to connect to BloomHealth backend API. Ensure FastAPI is running on port 8000."
        onRetry={() => refetch()}
      />
    );
  }

  const { kpis, admission_trend, bed_occupancy_trend, department_demand, resource_availability, operational_alerts, activity_feed } =
    data;

  const trendWithBand = admission_trend.map((pt) => ({
    ...pt,
    uncertainty_band:
      pt.lower_bound !== null && pt.upper_bound !== null ? [pt.lower_bound, pt.upper_bound] : null,
  }));

  const occTone =
    kpis.projected_occupancy_pct_24h >= 95
      ? 'negative'
      : kpis.projected_occupancy_pct_24h >= 85
      ? 'warning'
      : 'positive';

  return (
    <div className="space-y-6">
      {/* Page Title Row */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-ink-mute">
            Hospital Command Center
          </span>
          <h1 className="text-2xl sm:text-4xl font-black tracking-tight text-ink mt-1">
            Operations Overview
          </h1>
          <p className="text-sm text-ink-body mt-1">
            Live synthetic operational status connected to Scikit-learn forecasts, bed capacity, staffing, and inventory intelligence.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            to="/optimization"
            className="px-5 py-2.5 rounded-3xl bg-canvas border border-ink text-ink text-sm font-semibold hover:bg-canvas-soft"
          >
            Run Optimization
          </Link>
          <Link
            to="/simulator"
            className="px-5 py-2.5 rounded-3xl bg-brand-primary text-ink text-sm font-bold hover:bg-brand-active"
          >
            Open Crisis Simulator
          </Link>
        </div>
      </div>

      {/* Primary KPI Grid (all 10 core metrics clearly surfaced) */}
      <div className="grid grid-cols-2 sm:grid-cols-2 xl:grid-cols-5 gap-3 sm:gap-4">
        <KpiCard
          label="Operational Beds"
          value={`${kpis.occupied_beds} / ${kpis.operational_beds}`}
          subtext={`${kpis.available_beds} available · ${kpis.total_beds} total (${kpis.maintenance_beds} maint.)`}
          badge={`${kpis.current_occupancy_pct}% Occupied`}
          badgeTone={kpis.current_occupancy_pct >= 85 ? 'warning' : 'positive'}
          icon={<BedDouble className="w-4 h-4" aria-hidden="true" />}
        />
        <KpiCard
          label="24h Expected Admissions"
          value={kpis.expected_admissions_24h}
          subtext={`Projected occupancy: ${kpis.projected_occupied_beds_24h} beds`}
          badge={`${kpis.projected_occupancy_pct_24h}% Proj.`}
          badgeTone={occTone}
          icon={<TrendingUp className="w-4 h-4" aria-hidden="true" />}
          highlightDark
        />
        <KpiCard
          label="Available Staff"
          value={`${kpis.available_staff} / ${kpis.total_staff}`}
          subtext={`Upcoming 72h shift gaps: ${kpis.staffing_gaps_72h}`}
          badge={kpis.staffing_gaps_72h > 0 ? `${kpis.staffing_gaps_72h} Gaps` : 'Covered'}
          badgeTone={kpis.staffing_gaps_72h > 0 ? 'warning' : 'positive'}
          icon={<Users className="w-4 h-4" aria-hidden="true" />}
        />
        <KpiCard
          label="Inventory Health"
          value={`${kpis.inventory_healthy} / ${kpis.inventory_total}`}
          subtext={`${kpis.inventory_critical} critical · ${kpis.inventory_warnings} at risk`}
          badge={kpis.inventory_warnings > 0 ? `${kpis.inventory_warnings} Warnings` : 'Healthy'}
          badgeTone={kpis.inventory_critical > 0 ? 'negative' : kpis.inventory_warnings > 0 ? 'warning' : 'positive'}
          icon={<Package className="w-4 h-4" aria-hidden="true" />}
        />
        <KpiCard
          label="Active Operational Alerts"
          value={kpis.active_alerts_count}
          subtext={`${kpis.critical_alerts_count} critical · ${kpis.pending_recommendations_count} pending reviews`}
          badge={kpis.critical_alerts_count > 0 ? 'Action Needed' : 'Monitored'}
          badgeTone={kpis.critical_alerts_count > 0 ? 'negative' : 'info'}
          icon={<BellRing className="w-4 h-4" aria-hidden="true" />}
          className="col-span-2 sm:col-span-1"
        />
      </div>

      {/* Main Analytics + Right Insights Rail */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Left 8 Columns: Charts & Department Table */}
        <div className="xl:col-span-8 space-y-5">
          {/* A. Patient Admission Trends */}
          <SectionCard
            title="Patient Admission Trends (Actual vs ML Forecast)"
            subtitle="Last 14 days historical admissions + 24h / 48h / 72h Scikit-learn forecast with 80% uncertainty band"
            action={
              <Link
                to="/forecasts"
                className="inline-flex items-center gap-1 text-xs font-bold text-ink hover:underline"
              >
                Full ML Evaluation <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
              </Link>
            }
          >
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={trendWithBand} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e8ebe6" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#454745' }} tickFormatter={(v) => String(v).slice(5)} />
                  <YAxis tick={{ fontSize: 11, fill: '#454745' }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#ffffff',
                      borderRadius: '16px',
                      border: '1px solid #d5dad2',
                      fontSize: '12px',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="uncertainty_band"
                    stroke="none"
                    fill="#9fe870"
                    fillOpacity={0.35}
                    name="80% Prediction Interval"
                  />
                  <Line
                    type="monotone"
                    dataKey="actual_admissions"
                    stroke="#0e0f0c"
                    strokeWidth={2.5}
                    dot={{ r: 3, fill: '#0e0f0c' }}
                    name="Actual Admissions"
                    connectNulls={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="predicted_admissions"
                    stroke="#2ead4b"
                    strokeWidth={2.5}
                    strokeDasharray="6 4"
                    dot={{ r: 4, fill: '#9fe870', stroke: '#0e0f0c', strokeWidth: 1.5 }}
                    name="ML Predicted"
                    connectNulls={false}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </SectionCard>

          {/* B. Bed Occupancy Trends + D. Resource Availability */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <SectionCard
              title="Bed Occupancy Trajectory"
              subtitle="Current vs +24h/+48h/+72h projected occupancy vs 85% warning threshold"
              action={
                <Link to="/beds" className="text-xs font-bold text-ink hover:underline">
                  Manage Beds
                </Link>
              }
            >
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={bed_occupancy_trend} margin={{ top: 10, right: 12, left: -16, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e8ebe6" />
                    <XAxis dataKey="label" tick={{ fontSize: 12, fill: '#454745' }} />
                    <YAxis domain={[50, 105]} tick={{ fontSize: 11, fill: '#454745' }} unit="%" />
                    <Tooltip
                      contentStyle={{ borderRadius: '16px', border: '1px solid #d5dad2', fontSize: '12px' }}
                    />
                    <ReferenceLine y={85} stroke="#b86700" strokeDasharray="4 4" label={{ value: '85% Warn', position: 'insideTopRight', fontSize: 10, fill: '#b86700' }} />
                    <ReferenceLine y={95} stroke="#d03238" strokeDasharray="4 4" />
                    <Area
                      type="monotone"
                      dataKey="occupancy_pct"
                      stroke="#0e0f0c"
                      strokeWidth={2.5}
                      fill="#c5edab"
                      fillOpacity={0.65}
                      name="Occupancy %"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </SectionCard>

            <SectionCard
              title="Resource Availability"
              subtitle="Current readiness across beds, qualified staff, and inventory"
            >
              <div className="space-y-4 pt-1">
                {[
                  { label: 'Bed Availability', pct: resource_availability.beds_available_pct, detail: `${kpis.available_beds} ready beds`, color: 'bg-brand-primary' },
                  { label: 'Staff Availability', pct: resource_availability.staff_available_pct, detail: `${kpis.available_staff} active staff`, color: 'bg-semantic-positive' },
                  { label: '72h Shift Coverage', pct: resource_availability.shift_coverage_pct, detail: `${kpis.staffing_gaps_72h} open slots`, color: 'bg-semantic-cyan' },
                  { label: 'Healthy Inventory SKUs', pct: resource_availability.inventory_healthy_pct, detail: `${kpis.inventory_healthy}/${kpis.inventory_total} SKUs`, color: 'bg-ink' },
                ].map((bar) => (
                  <div key={bar.label}>
                    <div className="flex items-center justify-between text-xs font-semibold mb-1.5">
                      <span className="text-ink">{bar.label}</span>
                      <span className="text-ink-body tabular-nums">
                        {bar.pct}% <span className="text-ink-mute font-normal">({bar.detail})</span>
                      </span>
                    </div>
                    <div className="w-full h-2.5 rounded-full bg-canvas-soft overflow-hidden">
                      <div
                        className={`h-full rounded-full ${bar.color}`}
                        style={{ width: `${Math.min(100, Math.max(0, bar.pct))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </SectionCard>
          </div>

          {/* C. Department Demand & Capacity Snapshot */}
          <SectionCard
            title="Department Demand & Projected Capacity (24h)"
            subtitle="Department-wise bed occupancy, ML expected admissions, and staffing gaps"
          >
            <div className="h-52 w-full mb-5">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={department_demand} margin={{ top: 5, right: 12, left: -14, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e8ebe6" />
                  <XAxis dataKey="department_name" tick={{ fontSize: 11, fill: '#454745' }} />
                  <YAxis tick={{ fontSize: 11, fill: '#454745' }} unit="%" domain={[0, 105]} />
                  <Tooltip contentStyle={{ borderRadius: '16px', border: '1px solid #d5dad2', fontSize: '12px' }} />
                  <ReferenceLine y={85} stroke="#b86700" strokeDasharray="3 3" />
                  <Bar dataKey="projected_occupancy_pct" name="24h Projected Occupancy %" radius={[10, 10, 0, 0]}>
                    {department_demand.map((entry) => (
                      <Cell
                        key={entry.department_code}
                        fill={
                          entry.projected_occupancy_pct >= 95
                            ? '#d03238'
                            : entry.projected_occupancy_pct >= 85
                            ? '#ffd11a'
                            : '#9fe870'
                        }
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div tabIndex={0} role="region" aria-labelledby="dept-snapshot-caption" className="table-scroll-region">
              <table className="w-full text-left border-collapse text-sm">
                <caption id="dept-snapshot-caption" className="sr-only">
                  Department capacity and demand snapshot
                </caption>
                <thead>
                  <tr className="bg-canvas-soft text-[11px] font-bold uppercase tracking-wider text-ink-body">
                    <th scope="col" className="py-3 px-3 rounded-l-xl">Department</th>
                    <th scope="col" className="py-3 px-3">Beds (Occ/Cap)</th>
                    <th scope="col" className="py-3 px-3">24h Adm Forecast</th>
                    <th scope="col" className="py-3 px-3">24h Proj. %</th>
                    <th scope="col" className="py-3 px-3">Staff Gaps</th>
                    <th scope="col" className="py-3 px-3 rounded-r-xl">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-canvas-soft tabular-nums">
                  {department_demand.map((d) => (
                    <tr key={d.department_code} className="hover:bg-canvas-soft/40">
                      <th scope="row" className="py-3 px-3 font-semibold text-ink">
                        {d.department_name}
                      </th>
                      <td className="py-3 px-3 text-ink-body">
                        {d.occupied_beds} / {d.operational_capacity}
                      </td>
                      <td className="py-3 px-3 font-semibold text-ink">{d.expected_admissions_24h}</td>
                      <td className="py-3 px-3 font-bold text-ink">{d.projected_occupancy_pct}%</td>
                      <td className="py-3 px-3 text-ink-body">{d.staffing_gap_72h}</td>
                      <td className="py-3 px-3">
                        <StatusPill label={d.risk_level} tone={severityToTone(d.risk_level)} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </SectionCard>
        </div>

        {/* Right 4 Columns: E. Operational Alerts & Activity Feed */}
        <div className="xl:col-span-4 space-y-5">
          <SectionCard
            title="Operational Alerts"
            subtitle="Auto-detected from live calculations"
            action={
              <Link to="/alerts" className="text-xs font-bold text-ink hover:underline">
                Review All
              </Link>
            }
          >
            <div className="space-y-3">
              {operational_alerts.length === 0 ? (
                <p className="text-sm text-ink-body">No active operational alerts.</p>
              ) : (
                operational_alerts.slice(0, 5).map((al) => (
                  <div
                    key={al.id}
                    className="p-3.5 rounded-2xl bg-canvas-soft/70 border border-[#d5dad2] space-y-1.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <StatusPill label={al.severity} tone={severityToTone(al.severity)} />
                      <span className="text-[11px] font-medium text-ink-mute">{al.department_name}</span>
                    </div>
                    <div className="text-sm font-bold text-ink leading-snug">{al.title}</div>
                    <p className="text-xs text-ink-body leading-relaxed">{al.description}</p>
                  </div>
                ))
              )}
            </div>
          </SectionCard>

          <SectionCard title="Operational Activity Feed" subtitle="Forecasts, alerts, optimizations & decisions">
            <ul className="space-y-3">
              {activity_feed.slice(0, 7).map((ev) => (
                <li key={ev.id} className="flex items-start gap-3 pb-3 border-b border-canvas-soft last:border-0 last:pb-0">
                  <span className="w-7 h-7 rounded-full bg-brand-pale flex items-center justify-center shrink-0 mt-0.5">
                    {ev.severity === 'Critical' || ev.severity === 'Warning' ? (
                      <AlertTriangle className="w-3.5 h-3.5 text-semantic-warning-deep" aria-hidden="true" />
                    ) : (
                      <Activity className="w-3.5 h-3.5 text-semantic-positive-deep" aria-hidden="true" />
                    )}
                  </span>
                  <div className="min-w-0">
                    <div className="text-[11px] font-bold uppercase tracking-wide text-ink-mute">
                      {ev.event_type}
                    </div>
                    <div className="text-xs font-semibold text-ink mt-0.5">{ev.title}</div>
                    <div className="text-xs text-ink-body mt-0.5 line-clamp-2">{ev.detail}</div>
                  </div>
                </li>
              ))}
            </ul>
          </SectionCard>
        </div>
      </div>
    </div>
  );
}
