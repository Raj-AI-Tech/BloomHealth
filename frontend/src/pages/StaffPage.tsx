import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { CalendarClock, Search, Users } from 'lucide-react';
import { fetchStaff, fetchStaffAvailability, fetchStaffShifts } from '../services/apiClient';
import {
  EmptyState,
  ErrorState,
  KpiCard,
  LoadingState,
  SectionCard,
  StatusPill,
} from '../components/common/UIPrimitives';

export default function StaffPage() {
  const [department, setDepartment] = useState('ALL');
  const [availableOnly, setAvailableOnly] = useState(false);
  const [search, setSearch] = useState('');

  const availQuery = useQuery({
    queryKey: ['staff-availability'],
    queryFn: fetchStaffAvailability,
  });

  const shiftsQuery = useQuery({
    queryKey: ['staff-shifts', department],
    queryFn: () => fetchStaffShifts(4, department),
  });

  const rosterQuery = useQuery({
    queryKey: ['staff-roster', department, availableOnly, search],
    queryFn: () => fetchStaff(department, 'ALL', availableOnly, search),
  });

  if (availQuery.isLoading || shiftsQuery.isLoading || rosterQuery.isLoading) {
    return <LoadingState message="Loading staff intelligence and shift coverage..." />;
  }
  if (availQuery.isError || !availQuery.data || !shiftsQuery.data || !rosterQuery.data) {
    return <ErrorState message="Failed to load staff intelligence." onRetry={() => availQuery.refetch()} />;
  }

  const { summary, departments, upcoming_gaps, assumption_note } = availQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-ink-mute">
            Module 4 · Intelligent Staff Management
          </span>
          <h1 className="text-3xl sm:text-4xl font-black tracking-tight text-ink mt-1">
            Staff Intelligence
          </h1>
          <p className="text-sm text-ink-body mt-1">{assumption_note}</p>
        </div>
        <Link
          to="/optimization"
          className="px-5 py-2.5 rounded-3xl bg-brand-primary text-ink text-sm font-bold hover:bg-brand-active"
        >
          Optimize Open Shifts (OR-Tools)
        </Link>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <KpiCard label="Total Staff" value={summary.total_staff} subtext="Fictional operational roster" icon={<Users className="w-4 h-4" aria-hidden="true" />} />
        <KpiCard label="Available Staff" value={summary.available_staff} badge="Active" badgeTone="positive" />
        <KpiCard label="On Leave" value={summary.on_leave} badge="Protected" badgeTone="neutral" />
        <KpiCard label="72h Shift Coverage" value={`${summary.shift_coverage_pct}%`} subtext={`${summary.filled_slots_72h}/${summary.required_slots_72h} slots`} />
        <KpiCard
          label="Upcoming Shift Gaps"
          value={summary.total_staffing_gap}
          badge={summary.total_staffing_gap > 0 ? 'Needs Review' : 'Full Coverage'}
          badgeTone={summary.total_staffing_gap > 0 ? 'warning' : 'positive'}
          highlightDark
        />
      </div>

      {/* Unit Coverage Cards */}
      <SectionCard title="Department Coverage & Qualification Readiness" subtitle="Next 72-hour shift coverage per department">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {departments.map((d) => (
            <div key={d.department_code} className="p-4 rounded-2xl bg-canvas-soft border border-[#d5dad2]">
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-sm text-ink">{d.department_name}</span>
                <StatusPill
                  label={d.staffing_gap_next_72h > 0 ? `${d.staffing_gap_next_72h} Gap` : 'Full'}
                  tone={d.staffing_gap_next_72h > 0 ? 'warning' : 'positive'}
                />
              </div>
              <div className="mt-2 text-2xl font-black text-ink tabular-nums">
                {d.filled_slots_next_72h} <span className="text-sm font-semibold text-ink-mute">/ {d.required_slots_next_72h}</span>
              </div>
              <div className="text-xs text-ink-body mt-1">
                {d.available_staff} active · {d.on_leave} on leave ({d.coverage_pct}% covered)
              </div>
            </div>
          ))}
        </div>
      </SectionCard>

      {/* Upcoming Shift Gaps & Shift Schedule */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <SectionCard
          className="xl:col-span-5"
          title="Detected Staffing Gaps"
          subtitle="Shifts below configured minimum staffing requirements"
        >
          {upcoming_gaps.length === 0 ? (
            <EmptyState
              title="All upcoming shift slots covered"
              description={`${summary.filled_slots_72h} of ${summary.required_slots_72h} shift slots in the next 72 hours meet configured minimums (${summary.shift_coverage_pct}% coverage).`}
            />
          ) : (
            <div className="space-y-3">
              {upcoming_gaps.map((g) => (
                <div key={g.shift_id} className="p-3.5 rounded-2xl bg-[#fff6cc]/70 border border-[#f5d547] flex items-center justify-between gap-3">
                  <div>
                    <div className="text-xs font-bold text-semantic-warning-content">
                      {g.department_name} · {g.shift_type} Shift
                    </div>
                    <div className="text-xs text-ink-body mt-0.5">
                      Date: {g.shift_date} · Req. Qual: {g.required_qualification}
                    </div>
                  </div>
                  <div className="text-right shrink-0">
                    <span className="text-lg font-black text-semantic-negative-darkest tabular-nums">
                      −{g.gap}
                    </span>
                    <div className="text-[11px] text-ink-body tabular-nums">
                      {g.assigned_staff}/{g.required_staff}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </SectionCard>

        <SectionCard
          className="xl:col-span-7"
          title="Upcoming Shift Schedule"
          subtitle="Morning, Evening, and Night shifts respecting qualifications & working-hour caps"
          action={
            <select
              aria-label="Filter shifts by department"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="px-3 py-1.5 rounded-xl border border-ink bg-canvas text-xs font-semibold"
            >
              <option value="ALL">All Departments</option>
              <option value="GEN_MED">General Medicine</option>
              <option value="EMERG">Emergency</option>
              <option value="SURG">Surgery</option>
              <option value="PEDS">Pediatrics</option>
              <option value="ORTHO">Orthopedics</option>
            </select>
          }
        >
          <div tabIndex={0} role="region" aria-labelledby="shifts-caption" className="table-scroll-region max-h-96 overflow-y-auto">
            <table className="w-full text-left border-collapse text-sm">
              <caption id="shifts-caption" className="sr-only">
                Shift slots and coverage
              </caption>
              <thead>
                <tr className="bg-canvas-soft text-[11px] font-bold uppercase tracking-wider text-ink-body">
                  <th scope="col" className="py-2.5 px-3">Date</th>
                  <th scope="col" className="py-2.5 px-3">Department</th>
                  <th scope="col" className="py-2.5 px-3">Shift</th>
                  <th scope="col" className="py-2.5 px-3">Qualification</th>
                  <th scope="col" className="py-2.5 px-3">Coverage</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-canvas-soft tabular-nums">
                {shiftsQuery.data.shifts.slice(0, 24).map((sh) => (
                  <tr key={sh.id} className="hover:bg-canvas-soft/40">
                    <td className="py-2.5 px-3 text-xs font-medium">{sh.shift_date}</td>
                    <th scope="row" className="py-2.5 px-3 font-semibold text-ink">
                      {sh.department_name}
                    </th>
                    <td className="py-2.5 px-3">
                      <span className="inline-flex items-center gap-1 text-xs font-semibold">
                        <CalendarClock className="w-3.5 h-3.5 text-ink-mute" aria-hidden="true" />
                        {sh.shift_type}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-xs text-ink-body">{sh.required_qualification}</td>
                    <td className="py-2.5 px-3">
                      <StatusPill
                        label={`${sh.assigned_count}/${sh.required_staff}${sh.gap > 0 ? ` (−${sh.gap})` : ''}`}
                        tone={sh.gap > 0 ? 'warning' : 'positive'}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>
      </div>

      {/* Staff Roster Directory */}
      <SectionCard
        title={`Staff Roster (${rosterQuery.data.count})`}
        subtitle="Qualifications, cross-training eligibility, and weekly hour limits"
        action={
          <div className="flex flex-wrap items-center gap-2">
            <label className="inline-flex items-center gap-1.5 text-xs font-semibold text-ink cursor-pointer">
              <input
                type="checkbox"
                checked={availableOnly}
                onChange={(e) => setAvailableOnly(e.target.checked)}
              />
              Available Only
            </label>
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-ink-mute absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
              <input
                type="search"
                aria-label="Search staff name or qualification"
                placeholder="Search name or qual..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-8 pr-3 py-1.5 rounded-xl border border-ink bg-canvas text-xs w-48"
              />
            </div>
          </div>
        }
      >
        <div tabIndex={0} role="region" aria-labelledby="roster-caption" className="table-scroll-region max-h-96 overflow-y-auto">
          <table className="w-full text-left border-collapse text-sm">
            <caption id="roster-caption" className="sr-only">
              Staff roster with roles and weekly hours
            </caption>
            <thead>
              <tr className="bg-canvas-soft text-[11px] font-bold uppercase tracking-wider text-ink-body">
                <th scope="col" className="py-2.5 px-3">ID</th>
                <th scope="col" className="py-2.5 px-3">Name</th>
                <th scope="col" className="py-2.5 px-3">Department</th>
                <th scope="col" className="py-2.5 px-3">Role / Qualification</th>
                <th scope="col" className="py-2.5 px-3">Pref. Shift</th>
                <th scope="col" className="py-2.5 px-3">Weekly Hrs</th>
                <th scope="col" className="py-2.5 px-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-canvas-soft tabular-nums">
              {rosterQuery.data.staff.slice(0, 40).map((s) => (
                <tr key={s.id} className="hover:bg-canvas-soft/40">
                  <td className="py-2.5 px-3 text-xs font-mono text-ink-mute">{s.staff_code}</td>
                  <th scope="row" className="py-2.5 px-3 font-semibold text-ink">
                    {s.full_name}
                    {s.cross_trained_departments && (
                      <span className="ml-2 text-[10px] px-2 py-0.5 rounded-full bg-brand-pale text-ink-deep font-semibold">
                        Cross: {s.cross_trained_departments}
                      </span>
                    )}
                  </th>
                  <td className="py-2.5 px-3 text-xs">{s.department_name}</td>
                  <td className="py-2.5 px-3 text-xs">
                    {s.role} <span className="text-ink-mute">({s.qualification})</span>
                  </td>
                  <td className="py-2.5 px-3 text-xs">{s.preferred_shift}</td>
                  <td className="py-2.5 px-3 text-xs font-semibold">
                    {s.assigned_hours_week} / {s.max_weekly_hours}h
                  </td>
                  <td className="py-2.5 px-3">
                    <StatusPill label={s.leave_status} tone={s.is_available ? 'positive' : 'negative'} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}
