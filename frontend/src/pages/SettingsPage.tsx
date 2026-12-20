import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Save, Shield } from 'lucide-react';
import {
  fetchDepartments,
  fetchSettings,
  getApiErrorMessage,
  updateDepartmentThresholds,
  updateSettings,
} from '../services/apiClient';
import type { DepartmentThresholdPayload } from '../types/api';
import {
  ErrorState,
  LoadingState,
  SectionCard,
  StatusPill,
} from '../components/common/UIPrimitives';

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const [savedMessage, setSavedMessage] = useState('');
  const [errorMessage, setErrorMessage] = useState('');

  const deptsQuery = useQuery({
    queryKey: ['departments'],
    queryFn: fetchDepartments,
  });

  const settingsQuery = useQuery({
    queryKey: ['system-settings'],
    queryFn: fetchSettings,
  });

  const [deptEdits, setDeptEdits] = useState<Record<number, DepartmentThresholdPayload>>({});

  const deptMutation = useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: DepartmentThresholdPayload }) =>
      updateDepartmentThresholds(id, payload),
    onSuccess: () => {
      setErrorMessage('');
      setSavedMessage('Department thresholds saved and alerts recalculated.');
      queryClient.invalidateQueries({ queryKey: ['departments'] });
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
      queryClient.invalidateQueries({ queryKey: ['bed-forecast'] });
      queryClient.invalidateQueries({ queryKey: ['staff-availability'] });
      queryClient.invalidateQueries({ queryKey: ['staff-shifts'] });
    },
    onError: (err: unknown) => {
      setSavedMessage('');
      setErrorMessage(getApiErrorMessage(err, 'Failed to update department thresholds.'));
    },
  });

  const settingMutation = useMutation({
    mutationFn: (updates: Record<string, string>) => updateSettings(updates),
    onSuccess: () => {
      setErrorMessage('');
      setSavedMessage('Global system settings updated.');
      queryClient.invalidateQueries({ queryKey: ['system-settings'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
    },
    onError: (err: unknown) => {
      setSavedMessage('');
      setErrorMessage(getApiErrorMessage(err, 'Failed to update system settings.'));
    },
  });

  if (deptsQuery.isLoading || settingsQuery.isLoading) {
    return <LoadingState message="Loading department thresholds and system settings..." />;
  }
  if (deptsQuery.isError || settingsQuery.isError || !deptsQuery.data || !settingsQuery.data) {
    return <ErrorState message="Failed to load system settings." onRetry={() => deptsQuery.refetch()} />;
  }

  return (
    <div className="space-y-6">
      <div>
        <span className="text-xs font-bold uppercase tracking-wider text-ink-mute">
          Module 10 · Configurable Operational Thresholds & Governance
        </span>
        <h1 className="text-3xl sm:text-4xl font-black tracking-tight text-ink mt-1">
          System Settings
        </h1>
        <p className="text-sm text-ink-body mt-1">
          Configure synthetic capacity alert thresholds and minimum shift assumptions. Changes trigger live alert recalculation.
        </p>
      </div>

      {savedMessage && (
        <div className="bg-brand-pale border border-brand-neutral rounded-2xl px-4 py-3 text-xs font-semibold text-ink-deep">
          {savedMessage}
        </div>
      )}
      {errorMessage && (
        <div className="bg-[#fde8e8] border border-[#f5bcbc] rounded-2xl px-4 py-3 text-xs font-semibold text-semantic-negative-darkest">
          {errorMessage}
        </div>
      )}

      <SectionCard
        title="Department Occupancy & Staffing Thresholds"
        subtitle="Warning/critical saturation percentages and synthetic minimum staff per shift"
      >
        <div className="space-y-4">
          {deptsQuery.data.departments.map((d) => {
            const val = deptEdits[d.id] || {
              warning_occupancy_pct: d.warning_occupancy_pct,
              critical_occupancy_pct: d.critical_occupancy_pct,
              min_staff_morning: d.min_staff_morning,
              min_staff_evening: d.min_staff_evening,
              min_staff_night: d.min_staff_night,
            };

            return (
              <div key={d.id} className="p-4 rounded-2xl bg-canvas-soft border border-[#d5dad2] flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div>
                  <div className="font-bold text-sm text-ink">{d.name} ({d.code})</div>
                  <div className="text-xs text-ink-body">{d.description}</div>
                </div>
                <div className="flex flex-wrap items-end gap-3">
                  <div>
                    <label className="block text-[10px] font-bold uppercase text-ink-mute">Warn %</label>
                    <input
                      type="number"
                      aria-label={`${d.name} warning threshold`}
                      value={val.warning_occupancy_pct}
                      onChange={(e) => setDeptEdits({ ...deptEdits, [d.id]: { ...val, warning_occupancy_pct: Number(e.target.value) } })}
                      className="w-20 px-2.5 py-1.5 rounded-xl border border-ink bg-canvas text-xs font-semibold"
                    />
                  </div>
                  <div>
                    <label className="block text-[10px] font-bold uppercase text-ink-mute">Crit %</label>
                    <input
                      type="number"
                      aria-label={`${d.name} critical threshold`}
                      value={val.critical_occupancy_pct}
                      onChange={(e) => setDeptEdits({ ...deptEdits, [d.id]: { ...val, critical_occupancy_pct: Number(e.target.value) } })}
                      className="w-20 px-2.5 py-1.5 rounded-xl border border-ink bg-canvas text-xs font-semibold"
                    />
                  </div>
                  <div>
                    <label className="block text-[10px] font-bold uppercase text-ink-mute">AM / PM / NT</label>
                    <div className="flex items-center gap-1">
                      <input
                        type="number"
                        aria-label={`${d.name} morning staff`}
                        value={val.min_staff_morning}
                        onChange={(e) => setDeptEdits({ ...deptEdits, [d.id]: { ...val, min_staff_morning: Number(e.target.value) } })}
                        className="w-14 px-2 py-1.5 rounded-xl border border-ink bg-canvas text-xs font-semibold"
                      />
                      <input
                        type="number"
                        aria-label={`${d.name} evening staff`}
                        value={val.min_staff_evening}
                        onChange={(e) => setDeptEdits({ ...deptEdits, [d.id]: { ...val, min_staff_evening: Number(e.target.value) } })}
                        className="w-14 px-2 py-1.5 rounded-xl border border-ink bg-canvas text-xs font-semibold"
                      />
                      <input
                        type="number"
                        aria-label={`${d.name} night staff`}
                        value={val.min_staff_night}
                        onChange={(e) => setDeptEdits({ ...deptEdits, [d.id]: { ...val, min_staff_night: Number(e.target.value) } })}
                        className="w-14 px-2 py-1.5 rounded-xl border border-ink bg-canvas text-xs font-semibold"
                      />
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => deptMutation.mutate({ id: d.id, payload: val })}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-3xl bg-brand-primary text-ink text-xs font-bold hover:bg-brand-active"
                  >
                    <Save className="w-3.5 h-3.5" aria-hidden="true" />
                    Save
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </SectionCard>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <SectionCard title="Platform Governance & Demo Accounts" subtitle="Responsible healthcare technology boundaries">
          <div className="space-y-3 text-xs text-ink-body">
            <div className="p-3.5 rounded-2xl bg-brand-pale border border-brand-neutral flex items-start gap-2.5">
              <Shield className="w-4 h-4 text-ink-deep shrink-0 mt-0.5" aria-hidden="true" />
              <div>
                <strong className="text-ink">Non-Clinical Scope:</strong> BloomHealth performs operational capacity forecasting and resource optimization only. It never diagnoses diseases, prescribes medication, or automates clinical care.
              </div>
            </div>
            <div className="p-3.5 rounded-2xl bg-canvas-soft border border-[#d5dad2] space-y-1">
              <div className="font-bold text-ink">Demo Credentials (Synthetic Prototype)</div>
              <div>Administrator: <code className="font-mono">admin@bloomhealth.demo</code> / <code className="font-mono">bloomhealth-demo</code></div>
              <div>Operations Coordinator: <code className="font-mono">ops@bloomhealth.demo</code> / <code className="font-mono">bloomhealth-ops</code></div>
            </div>
          </div>
        </SectionCard>

        <SectionCard title="System Configuration Registry" subtitle="Persisted key-value configuration">
          <div className="space-y-2.5">
            {settingsQuery.data.settings.map((s) => (
              <div
                key={s.key}
                className="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 p-3 rounded-2xl bg-canvas-soft text-xs"
              >
                <div className="min-w-0">
                  <div className="font-mono font-bold text-ink break-all">{s.key}</div>
                  <div className="text-ink-mute">{s.description}</div>
                </div>
                <div className="flex flex-wrap items-center gap-2 min-w-0">
                  {s.value.length > 24 ? (
                    <span className="rounded-2xl bg-canvas border border-[#d5dad2] px-3 py-1.5 text-xs font-medium text-ink-body break-words max-w-full">
                      {s.value}
                    </span>
                  ) : (
                    <StatusPill label={s.value} tone="neutral" />
                  )}
                  {s.key === 'bed_warning_threshold' && (
                    <button
                      type="button"
                      onClick={() => settingMutation.mutate({ [s.key]: s.value === '85' ? '82' : '85' })}
                      className="px-2.5 py-1 rounded-full bg-canvas border border-ink text-[11px] font-semibold shrink-0"
                    >
                      Toggle 82/85
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
