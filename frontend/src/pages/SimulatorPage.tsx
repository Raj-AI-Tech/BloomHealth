import React, { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { AlertTriangle, Flame, RotateCcw, ShieldAlert } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { runSimulation } from '../services/apiClient';
import type { SimulationResult } from '../types/api';
import {
  KpiCard,
  SectionCard,
  StatusPill,
  severityToTone,
} from '../components/common/UIPrimitives';

const DEFAULT_PARAMS = {
  scenario_name: 'Winter Surge + Supplier Delay',
  admission_increase_pct: 25,
  emergency_surge_pct: 35,
  bed_capacity_reduction_pct: 5,
  staff_unavailable_pct: 12,
  supplier_delay_days: 4,
  target_department: 'ALL',
  department_demand_boost_pct: 0,
};

export default function SimulatorPage() {
  const [params, setParams] = useState(DEFAULT_PARAMS);
  const [result, setResult] = useState<SimulationResult | null>(null);

  const simMutation = useMutation({
    mutationFn: runSimulation,
    onSuccess: (data) => setResult(data),
  });

  function handlePreset(preset: 'surge30' | 'staff_crisis' | 'supply_shock') {
    if (preset === 'surge30') {
      const next = {
        ...DEFAULT_PARAMS,
        scenario_name: '+30% Admission & Emergency Surge',
        admission_increase_pct: 30,
        emergency_surge_pct: 45,
        bed_capacity_reduction_pct: 0,
        staff_unavailable_pct: 10,
        supplier_delay_days: 3,
      };
      setParams(next);
      simMutation.mutate(next);
    } else if (preset === 'staff_crisis') {
      const next = {
        ...DEFAULT_PARAMS,
        scenario_name: 'Severe Staff Unavailability (-25%)',
        admission_increase_pct: 15,
        emergency_surge_pct: 20,
        bed_capacity_reduction_pct: 10,
        staff_unavailable_pct: 25,
        supplier_delay_days: 2,
      };
      setParams(next);
      simMutation.mutate(next);
    } else {
      const next = {
        ...DEFAULT_PARAMS,
        scenario_name: '7-Day Supply Chain Disruption',
        admission_increase_pct: 20,
        emergency_surge_pct: 25,
        bed_capacity_reduction_pct: 5,
        staff_unavailable_pct: 10,
        supplier_delay_days: 7,
      };
      setParams(next);
      simMutation.mutate(next);
    }
  }

  function handleReset() {
    const clean = {
      scenario_name: 'Baseline Check (0% Stress)',
      admission_increase_pct: 0,
      emergency_surge_pct: 0,
      bed_capacity_reduction_pct: 0,
      staff_unavailable_pct: 0,
      supplier_delay_days: 0,
      target_department: 'ALL',
      department_demand_boost_pct: 0,
    };
    setParams(clean);
    setResult(null);
  }

  const deptChartData =
    result?.department_comparison.map((row) => ({
      department: row.normal.department_name,
      normalPct: row.normal.projected_occupancy_pct,
      crisisPct: row.crisis.projected_occupancy_pct,
    })) || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-ink-mute">
            Module 8 · Non-Mutating Hospital Crisis Simulator
          </span>
          <h1 className="text-3xl sm:text-4xl font-black tracking-tight text-ink mt-1">
            Crisis Simulator
          </h1>
          <p className="text-sm text-ink-body mt-1">
            Stress-test hospital admissions, bed capacity, staffing availability, and supplier delays on an isolated copy of backend state without modifying database records.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => handlePreset('surge30')}
            className="px-3.5 py-2 rounded-3xl bg-canvas border border-ink text-xs font-semibold hover:bg-canvas-soft"
          >
            Preset: +30% Surge
          </button>
          <button
            type="button"
            onClick={() => handlePreset('staff_crisis')}
            className="px-3.5 py-2 rounded-3xl bg-canvas border border-ink text-xs font-semibold hover:bg-canvas-soft"
          >
            Preset: Staff Shortage
          </button>
          <button
            type="button"
            onClick={() => handlePreset('supply_shock')}
            className="px-3.5 py-2 rounded-3xl bg-canvas border border-ink text-xs font-semibold hover:bg-canvas-soft"
          >
            Preset: Supply Delay
          </button>
          <button
            type="button"
            onClick={handleReset}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-3xl bg-canvas-soft text-ink text-xs font-semibold hover:bg-[#dce1d9]"
          >
            <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />
            Reset
          </button>
        </div>
      </div>

      {/* Controls + Live Run */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <SectionCard
          className="xl:col-span-4"
          title="Scenario Controls"
          subtitle="Adjust operational stress parameters"
        >
          <div className="space-y-4">
            <div>
              <label htmlFor="sim-name" className="block text-xs font-semibold text-ink mb-1">
                Scenario Name
              </label>
              <input
                id="sim-name"
                type="text"
                value={params.scenario_name}
                onChange={(e) => setParams({ ...params, scenario_name: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-ink bg-canvas text-sm"
              />
            </div>

            {[
              { id: 'adm-inc', label: 'Hospital Admission Demand Increase', key: 'admission_increase_pct', min: -10, max: 80, unit: '%' },
              { id: 'em-surge', label: 'Emergency Dept Additional Surge', key: 'emergency_surge_pct', min: 0, max: 100, unit: '%' },
              { id: 'bed-red', label: 'Operational Bed Capacity Reduction', key: 'bed_capacity_reduction_pct', min: 0, max: 40, unit: '%' },
              { id: 'staff-red', label: 'Staff Availability Reduction', key: 'staff_unavailable_pct', min: 0, max: 50, unit: '%' },
              { id: 'sup-delay', label: 'Inventory Supplier Lead Delay', key: 'supplier_delay_days', min: 0, max: 14, unit: ' days' },
            ].map((ctrl) => (
              <div key={ctrl.id}>
                <div className="flex justify-between text-xs font-semibold mb-1">
                  <label htmlFor={ctrl.id}>{ctrl.label}</label>
                  <span className="tabular-nums font-bold text-ink">
                    {Number(params[ctrl.key as keyof typeof params]) > 0 && ctrl.unit === '%' ? '+' : ''}
                    {params[ctrl.key as keyof typeof params]}
                    {ctrl.unit}
                  </span>
                </div>
                <input
                  id={ctrl.id}
                  type="range"
                  min={ctrl.min}
                  max={ctrl.max}
                  value={Number(params[ctrl.key as keyof typeof params])}
                  onChange={(e) => setParams({ ...params, [ctrl.key]: Number(e.target.value) })}
                  className="w-full accent-[#0e0f0c]"
                />
              </div>
            ))}

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label htmlFor="sim-dept" className="block text-xs font-semibold text-ink mb-1">
                  Target Dept Boost
                </label>
                <select
                  id="sim-dept"
                  value={params.target_department}
                  onChange={(e) => setParams({ ...params, target_department: e.target.value })}
                  className="w-full px-2.5 py-2 rounded-xl border border-ink bg-canvas text-xs font-semibold"
                >
                  <option value="ALL">None</option>
                  <option value="GEN_MED">General Medicine</option>
                  <option value="EMERG">Emergency</option>
                  <option value="SURG">Surgery</option>
                  <option value="PEDS">Pediatrics</option>
                  <option value="ORTHO">Orthopedics</option>
                </select>
              </div>
              <div>
                <label htmlFor="sim-dept-boost" className="block text-xs font-semibold text-ink mb-1">
                  Dept Boost (%)
                </label>
                <input
                  id="sim-dept-boost"
                  type="number"
                  min={0}
                  max={100}
                  value={params.department_demand_boost_pct}
                  onChange={(e) => setParams({ ...params, department_demand_boost_pct: Number(e.target.value) })}
                  className="w-full px-2.5 py-2 rounded-xl border border-ink bg-canvas text-xs font-semibold"
                />
              </div>
            </div>

            <button
              type="button"
              onClick={() => simMutation.mutate(params)}
              disabled={simMutation.isPending}
              className="w-full inline-flex items-center justify-center gap-2 px-5 py-3 rounded-3xl bg-brand-primary text-ink text-sm font-bold hover:bg-brand-active disabled:opacity-60"
            >
              <Flame className="w-4 h-4" aria-hidden="true" />
              {simMutation.isPending ? 'Simulating Full Pipeline...' : 'Run Crisis Simulation'}
            </button>
            {simMutation.isError && (
              <p className="text-xs font-semibold text-semantic-negative">
                Simulation failed. Please retry or check backend connectivity.
              </p>
            )}
          </div>
        </SectionCard>

        {/* Results Comparison Panel */}
        <div className="xl:col-span-8 space-y-5">
          {!result ? (
            <div className="bg-canvas rounded-3xl p-12 border border-[#d7dcd4] text-center">
              <Flame className="w-10 h-10 text-ink mx-auto mb-3" aria-hidden="true" />
              <h2 className="text-xl font-black text-ink">Ready to Simulate Crisis Impact</h2>
              <p className="text-sm text-ink-body mt-2 max-w-lg mx-auto">
                Adjust the scenario sliders or choose a quick preset, then click <strong>Run Crisis Simulation</strong> to compare Normal vs Crisis occupancy, staffing OR-Tools feasibility, inventory depletion, and newly generated alerts.
              </p>
            </div>
          ) : (
            <>
              <div className="bg-ink text-brand-primary rounded-2xl px-4 py-3 text-xs font-semibold flex items-center justify-between gap-2">
                <span>
                  [SIMULATED OUTPUT · {result.run_code}] {result.notice}
                </span>
                <StatusPill label={result.optimization_summary.status} tone="lime" />
              </div>

              {/* Normal vs Crisis Delta Cards */}
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                <KpiCard
                  label="Simulated Admissions"
                  value={result.comparison.crisis.expected_admissions}
                  subtext={`Normal: ${result.comparison.normal.expected_admissions}`}
                  badge={`+${result.comparison.deltas.admission_delta}`}
                  badgeTone="warning"
                />
                <KpiCard
                  label="Crisis Occupancy %"
                  value={`${result.comparison.crisis.projected_occupancy_pct}%`}
                  subtext={`Normal: ${result.comparison.normal.projected_occupancy_pct}% · Gap: ${result.comparison.crisis.capacity_gap} beds`}
                  badge={`+${result.comparison.deltas.occupancy_pct_delta}%`}
                  badgeTone={result.comparison.crisis.projected_occupancy_pct >= 95 ? 'negative' : 'warning'}
                  highlightDark
                />
                <KpiCard
                  label="Post-Opt Staff Gap"
                  value={result.comparison.crisis.staffing_gap_after_opt}
                  subtext={`Avail staff: ${result.comparison.crisis.available_staff} (Normal gap: ${result.comparison.normal.staffing_gap_after_opt})`}
                  badge={result.comparison.crisis.staffing_gap_after_opt > 0 ? 'Unmet Slots' : 'Covered'}
                  badgeTone={result.comparison.crisis.staffing_gap_after_opt > 0 ? 'negative' : 'positive'}
                />
                <KpiCard
                  label="Inventory At Risk"
                  value={result.comparison.crisis.inventory_items_at_risk}
                  subtext={`Normal at risk: ${result.comparison.normal.inventory_items_at_risk}`}
                  badge={`+${result.comparison.deltas.inventory_risk_delta} SKUs`}
                  badgeTone={result.comparison.crisis.inventory_items_at_risk > 0 ? 'negative' : 'positive'}
                />
              </div>

              {/* Department Normal vs Crisis Chart */}
              <SectionCard title="Normal vs Crisis Bed Occupancy by Department (%)" subtitle="Simulated projection comparison">
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={deptChartData} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e8ebe6" />
                      <XAxis dataKey="department" tick={{ fontSize: 11 }} />
                      <YAxis unit="%" tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={{ borderRadius: '14px', fontSize: '12px' }} />
                      <Legend wrapperStyle={{ fontSize: '12px' }} />
                      <Bar dataKey="normalPct" name="Normal Projected %" fill="#9fe870" radius={[8, 8, 0, 0]} />
                      <Bar dataKey="crisisPct" name="Crisis Projected %" fill="#d03238" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </SectionCard>

              {/* Simulated Alerts + Optimization Result */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <SectionCard title={`Simulated Alerts (${result.simulated_alerts.length})`} subtitle="Triggered by simulated thresholds">
                  <div className="space-y-2.5 max-h-64 overflow-y-auto">
                    {result.simulated_alerts.length === 0 ? (
                      <p className="text-sm text-ink-body">No threshold breaches under this scenario.</p>
                    ) : (
                      result.simulated_alerts.map((al, i) => (
                        <div key={i} className="p-3 rounded-2xl bg-canvas-soft border border-[#d5dad2]">
                          <div className="flex items-center justify-between gap-2">
                            <StatusPill label={al.severity} tone={severityToTone(al.severity)} />
                            <span className="text-[11px] font-semibold text-ink-mute">{al.department}</span>
                          </div>
                          <div className="text-xs font-bold text-ink mt-1">{al.title}</div>
                          <p className="text-xs text-ink-body mt-0.5">{al.evidence}</p>
                        </div>
                      ))
                    )}
                  </div>
                </SectionCard>

                <SectionCard title="Simulated OR-Tools Plan & Inventory Risk" subtitle={result.optimization_summary.explanation}>
                  <div className="space-y-3 text-xs">
                    <div className="p-3 rounded-2xl bg-brand-pale border border-brand-neutral">
                      <span className="font-bold text-ink-deep">OR-Tools Status:</span> {result.optimization_summary.status} · Unfilled {result.optimization_summary.unfilled_before} → {result.optimization_summary.unfilled_after}
                    </div>
                    {result.critical_inventory_items.length > 0 && (
                      <div className="p-3 rounded-2xl bg-[#fde8e8] border border-[#f5bcbc] text-semantic-negative-darkest">
                        <div className="font-bold flex items-center gap-1.5 mb-1">
                          <ShieldAlert className="w-4 h-4" aria-hidden="true" />
                          Critical Inventory Depletion Risks ({result.critical_inventory_items.length})
                        </div>
                        <ul className="space-y-1">
                          {result.critical_inventory_items.slice(0, 5).map((it) => (
                            <li key={it.item_code}>
                              • {it.name}: {it.days_remaining}d left (lead {it.effective_lead_time_days}d)
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {result.simulated_recommendations.map((rec, i) => (
                      <div key={i} className="p-3 rounded-2xl bg-canvas-soft border border-[#d5dad2]">
                        <div className="font-bold text-ink flex items-center gap-1.5">
                          <AlertTriangle className="w-3.5 h-3.5 text-semantic-warning-deep" aria-hidden="true" />
                          {rec.title}
                        </div>
                        <p className="text-ink-body mt-0.5">{rec.suggested_action}</p>
                      </div>
                    ))}
                  </div>
                </SectionCard>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
