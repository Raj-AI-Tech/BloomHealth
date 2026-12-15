import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { BedDouble, Search, Wrench } from 'lucide-react';
import { fetchBedForecast, fetchBeds, updateBedStatus } from '../services/apiClient';
import type { BedItem } from '../types/api';
import {
  ConfirmDialog,
  EmptyState,
  ErrorState,
  KpiCard,
  LoadingState,
  SectionCard,
  StatusPill,
  severityToTone,
} from '../components/common/UIPrimitives';

const DEPT_TABS = [
  { code: 'ALL', label: 'All Departments' },
  { code: 'GEN_MED', label: 'General Medicine' },
  { code: 'EMERG', label: 'Emergency' },
  { code: 'SURG', label: 'Surgery' },
  { code: 'PEDS', label: 'Pediatrics' },
  { code: 'ORTHO', label: 'Orthopedics' },
];

const STATUS_FILTERS: Array<string> = ['ALL', 'Available', 'Occupied', 'Reserved', 'Cleaning', 'Maintenance'];

const TILE_STYLES: Record<BedItem['status'], string> = {
  Available: 'bg-brand-pale border-brand-neutral text-ink-deep hover:border-semantic-positive',
  Occupied: 'bg-[#e6f3ff] border-[#a8d4ff] text-[#0c4a6e] hover:border-[#0284c7]',
  Reserved: 'bg-[#f3ebff] border-[#d2b8ff] text-[#4c1d95] hover:border-[#7c3aed]',
  Cleaning: 'bg-[#fff6cc] border-[#f5d547] text-semantic-warning-content hover:border-semantic-warning-deep',
  Maintenance: 'bg-[#fde8e8] border-[#f5bcbc] text-semantic-negative-darkest hover:border-semantic-negative',
};

export default function BedsPage() {
  const [department, setDepartment] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [search, setSearch] = useState('');
  const [selectedBed, setSelectedBed] = useState<BedItem | null>(null);
  const [nextStatus, setNextStatus] = useState<BedItem['status']>('Available');
  const [notes, setNotes] = useState('');
  const queryClient = useQueryClient();

  const bedsQuery = useQuery({
    queryKey: ['beds', department, statusFilter, search],
    queryFn: () => fetchBeds(department, statusFilter, search),
  });

  const forecastQuery = useQuery({
    queryKey: ['bed-forecast'],
    queryFn: fetchBedForecast,
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, status, note }: { id: number; status: BedItem['status']; note?: string }) =>
      updateBedStatus(id, status, note),
    onSuccess: () => {
      setSelectedBed(null);
      queryClient.invalidateQueries({ queryKey: ['beds'] });
      queryClient.invalidateQueries({ queryKey: ['bed-forecast'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
    },
  });

  if (bedsQuery.isLoading || forecastQuery.isLoading) {
    return <LoadingState message="Loading live bed inventory and predictive occupancy..." />;
  }
  if (bedsQuery.isError || forecastQuery.isError || !bedsQuery.data || !forecastQuery.data) {
    return <ErrorState message="Failed to load bed management data." onRetry={() => bedsQuery.refetch()} />;
  }

  const { summary, beds } = bedsQuery.data;
  const bedFc = forecastQuery.data;

  function openBedModal(bed: BedItem) {
    setSelectedBed(bed);
    setNextStatus(bed.status);
    setNotes(bed.notes || '');
  }

  return (
    <div className="space-y-6">
      <div>
        <span className="text-xs font-bold uppercase tracking-wider text-ink-mute">
          Module 3 · Smart Bed & Facility Management
        </span>
        <h1 className="text-3xl sm:text-4xl font-black tracking-tight text-ink mt-1">
          Bed Management
        </h1>
        <p className="text-sm text-ink-body mt-1">
          Live synthetic capacity across 200 beds linked directly to 24h–72h ML admission projections. Click any bed tile to update operational status.
        </p>
      </div>

      {/* Top KPI Strip */}
      {statusMutation.isError && (
        <div className="bg-[#fde8e8] border border-[#f5bcbc] rounded-2xl px-4 py-3 text-xs font-semibold text-semantic-negative-darkest">
          Unable to update bed status. Please check administrator authorization and try again.
        </div>
      )}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        <KpiCard label="Total Beds" value={summary.total_beds} subtext={`${summary.operational_beds} operational`} />
        <KpiCard label="Occupied" value={summary.occupied_beds} badge={`${summary.occupancy_pct}%`} badgeTone={summary.occupancy_pct >= 85 ? 'warning' : 'info'} />
        <KpiCard label="Available" value={summary.available_beds} badge="Ready" badgeTone="positive" />
        <KpiCard label="Reserved" value={summary.reserved_beds} subtext="Pending transfer" />
        <KpiCard label="Cleaning (EVS)" value={summary.cleaning_beds} badge="Turnover" badgeTone="warning" />
        <KpiCard label="Maintenance" value={summary.maintenance_beds} badge="Offline" badgeTone="negative" icon={<Wrench className="w-4 h-4" aria-hidden="true" />} />
      </div>

      {/* Predictive Bed Demand by Department */}
      <SectionCard
        title="Department-Aware Predictive Bed Demand"
        subtitle={bedFc.formula}
      >
        <div tabIndex={0} role="region" aria-labelledby="bed-fc-caption" className="table-scroll-region">
          <table className="w-full text-left border-collapse text-sm">
            <caption id="bed-fc-caption" className="sr-only">
              Department bed projections for 24h, 48h, and 72h
            </caption>
            <thead>
              <tr className="bg-canvas-soft text-[11px] font-bold uppercase tracking-wider text-ink-body">
                <th scope="col" className="py-3 px-3 rounded-l-xl">Department</th>
                <th scope="col" className="py-3 px-3">Op. Cap</th>
                <th scope="col" className="py-3 px-3">Current Occ</th>
                <th scope="col" className="py-3 px-3">+24h Adm / Dis</th>
                <th scope="col" className="py-3 px-3">24h Proj. %</th>
                <th scope="col" className="py-3 px-3">48h Proj. %</th>
                <th scope="col" className="py-3 px-3">72h Proj. %</th>
                <th scope="col" className="py-3 px-3 rounded-r-xl">24h Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-canvas-soft tabular-nums">
              {bedFc.departments.map((d) => {
                const h24 = d.horizons['24h'];
                const h48 = d.horizons['48h'];
                const h72 = d.horizons['72h'];
                return (
                  <tr key={d.department_code} className="hover:bg-canvas-soft/40">
                    <th scope="row" className="py-3 px-3 font-semibold text-ink">
                      {d.department_name}
                      <span className="block text-[11px] font-normal text-ink-mute">
                        {d.cleaning_beds} cleaning · {d.maintenance_beds} maint.
                      </span>
                    </th>
                    <td className="py-3 px-3">{d.operational_capacity}</td>
                    <td className="py-3 px-3">
                      {d.occupied_beds} ({d.current_occupancy_pct}%)
                    </td>
                    <td className="py-3 px-3">
                      +{h24.expected_admissions} / −{h24.expected_discharges}
                    </td>
                    <td className="py-3 px-3 font-bold">
                      {h24.projected_occupancy_pct}%
                      {h24.potential_bed_gap > 0 && (
                        <span className="text-xs text-semantic-negative ml-1">(Gap {h24.potential_bed_gap})</span>
                      )}
                    </td>
                    <td className="py-3 px-3">{h48.projected_occupancy_pct}%</td>
                    <td className="py-3 px-3">{h72.projected_occupancy_pct}%</td>
                    <td className="py-3 px-3">
                      <StatusPill label={h24.risk_level} tone={severityToTone(h24.risk_level)} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </SectionCard>

      {/* Interactive Bed Grid */}
      <SectionCard
        title={`Live Bed Map (${beds.length} shown)`}
        subtitle="Filter by department, operational status, or search by bed ID / ward"
        action={
          <div className="flex flex-wrap items-center gap-2 text-xs font-semibold">
            <span className="px-2.5 py-1 rounded-full bg-brand-pale text-ink-deep">Available</span>
            <span className="px-2.5 py-1 rounded-full bg-[#e6f3ff] text-[#0c4a6e]">Occupied</span>
            <span className="px-2.5 py-1 rounded-full bg-[#f3ebff] text-[#4c1d95]">Reserved</span>
            <span className="px-2.5 py-1 rounded-full bg-[#fff6cc] text-semantic-warning-content">Cleaning</span>
            <span className="px-2.5 py-1 rounded-full bg-[#fde8e8] text-semantic-negative-darkest">Maintenance</span>
          </div>
        }
      >
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 mb-5">
          <div className="flex flex-wrap gap-1.5">
            {DEPT_TABS.map((t) => (
              <button
                key={t.code}
                type="button"
                onClick={() => setDepartment(t.code)}
                className={`px-3.5 py-1.5 rounded-full text-xs font-semibold transition-colors ${
                  department === t.code ? 'bg-ink text-brand-primary' : 'bg-canvas-soft text-ink-body hover:text-ink'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filter by bed status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-3 py-2 rounded-xl border border-ink bg-canvas text-xs font-semibold"
            >
              {STATUS_FILTERS.map((s) => (
                <option key={s} value={s}>
                  {s === 'ALL' ? 'All Statuses' : s}
                </option>
              ))}
            </select>

            <div className="relative">
              <Search className="w-3.5 h-3.5 text-ink-mute absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
              <input
                type="search"
                aria-label="Search bed ID or ward"
                placeholder="Search bed ID or ward..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-8 pr-3 py-2 rounded-xl border border-ink bg-canvas text-xs w-48"
              />
            </div>
          </div>
        </div>

        {beds.length === 0 ? (
          <EmptyState title="No matching beds" description="Try clearing the search query or selecting All Departments." />
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 xl:grid-cols-8 gap-2.5">
            {beds.map((bed) => (
              <button
                key={bed.id}
                type="button"
                onClick={() => openBedModal(bed)}
                className={`text-left p-3 rounded-2xl border transition-all ${TILE_STYLES[bed.status]}`}
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="font-bold text-xs">{bed.bed_code}</span>
                  <BedDouble className="w-3.5 h-3.5 opacity-75" aria-hidden="true" />
                </div>
                <div className="text-[11px] font-semibold mt-1 truncate">{bed.status}</div>
                <div className="text-[10px] opacity-80 truncate">{bed.ward}</div>
              </button>
            ))}
          </div>
        )}
      </SectionCard>

      {/* Bed Status Update Modal */}
      <ConfirmDialog
        open={Boolean(selectedBed)}
        title={selectedBed ? `Update Bed ${selectedBed.bed_code}` : 'Update Bed'}
        description={
          selectedBed
            ? `${selectedBed.department_name} · ${selectedBed.ward} (${selectedBed.bed_category}). Updating status recalculates operational alerts automatically.`
            : ''
        }
        confirmLabel={statusMutation.isPending ? 'Saving...' : 'Save Status'}
        onConfirm={() => {
          if (selectedBed) {
            statusMutation.mutate({ id: selectedBed.id, status: nextStatus, note: notes });
          }
        }}
        onClose={() => setSelectedBed(null)}
      >
        <div className="space-y-3">
          <div>
            <label htmlFor="bed-status-select" className="block text-xs font-semibold text-ink mb-1">
              Operational Status
            </label>
            <select
              id="bed-status-select"
              value={nextStatus}
              onChange={(e) => setNextStatus(e.target.value as BedItem['status'])}
              className="w-full px-3 py-2 rounded-xl border border-ink bg-canvas text-sm font-medium"
            >
              {STATUS_FILTERS.filter((s) => s !== 'ALL').map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="bed-notes-input" className="block text-xs font-semibold text-ink mb-1">
              Operational Note (optional)
            </label>
            <input
              id="bed-notes-input"
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g., EVS deep clean scheduled"
              className="w-full px-3 py-2 rounded-xl border border-ink bg-canvas text-sm"
            />
          </div>
        </div>
      </ConfirmDialog>
    </div>
  );
}
