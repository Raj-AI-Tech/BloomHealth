import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { AlertTriangle, PackageCheck, Search } from 'lucide-react';
import { fetchInventory } from '../services/apiClient';
import {
  ErrorState,
  KpiCard,
  LoadingState,
  SectionCard,
  StatusPill,
  severityToTone,
} from '../components/common/UIPrimitives';

const CATEGORIES = ['ALL', 'PPE', 'Consumables', 'IV & Fluids', 'Wound Care', 'Sanitation', 'Surgical Supplies'];

export default function InventoryPage() {
  const [category, setCategory] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [search, setSearch] = useState('');

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['inventory', category, statusFilter, search],
    queryFn: () => fetchInventory(category, statusFilter, search),
  });

  if (isLoading) return <LoadingState message="Forecasting medical supply depletion..." />;
  if (isError || !data) return <ErrorState message="Failed to load inventory intelligence." onRetry={() => refetch()} />;

  const { summary, items, admission_demand_multiplier, formulas } = data;
  const criticalItems = items.filter((i) => i.stock_status === 'Critical');

  return (
    <div className="space-y-6">
      <div>
        <span className="text-xs font-bold uppercase tracking-wider text-ink-mute">
          Module 5 · Predictive Medical Inventory Intelligence
        </span>
        <h1 className="text-3xl sm:text-4xl font-black tracking-tight text-ink mt-1">
          Inventory Intelligence
        </h1>
        <p className="text-sm text-ink-body mt-1">
          Exponential smoothing daily consumption scaled by 24h ML admission demand ({admission_demand_multiplier}x multiplier).
        </p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <KpiCard label="Total Tracked SKUs" value={summary.total_items} subtext="6 operational categories" icon={<PackageCheck className="w-4 h-4" aria-hidden="true" />} />
        <KpiCard label="Healthy Stock" value={summary.healthy_count} badge="Above Reorder" badgeTone="positive" />
        <KpiCard label="Low Stock" value={summary.low_count} badge="Reorder Soon" badgeTone="warning" />
        <KpiCard label="Critical Stock" value={summary.critical_count} badge="Lead-Time Risk" badgeTone="negative" highlightDark />
        <KpiCard label="Demand Multiplier" value={`${admission_demand_multiplier}x`} subtext="Linked to 24h ML forecast" />
      </div>

      {/* Critical Alert Strip */}
      {criticalItems.length > 0 && (
        <div className="bg-[#fde8e8] border border-[#f5bcbc] rounded-2xl p-4 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-semantic-negative shrink-0 mt-0.5" aria-hidden="true" />
          <div className="text-xs text-semantic-negative-darkest">
            <strong className="font-bold">Lead-Time Depletion Warning:</strong>{' '}
            {criticalItems.map((c) => `${c.name} (${c.days_remaining ?? '—'}d left vs ${c.supplier_lead_time_days}d lead)`).join(' · ')}
          </div>
        </div>
      )}

      {/* Stock Register */}
      <SectionCard
        title={`Predictive Stock Register (${items.length} items)`}
        subtitle={`Formulas: ${formulas.days_remaining} · ${formulas.reorder_point}`}
      >
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 mb-5">
          <div className="flex flex-wrap gap-1.5">
            {CATEGORIES.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setCategory(cat)}
                className={`px-3.5 py-1.5 rounded-full text-xs font-semibold ${
                  category === cat ? 'bg-ink text-brand-primary' : 'bg-canvas-soft text-ink-body hover:text-ink'
                }`}
              >
                {cat === 'ALL' ? 'All Categories' : cat}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2">
            <select
              aria-label="Filter by stock status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-3 py-2 rounded-xl border border-ink bg-canvas text-xs font-semibold"
            >
              <option value="ALL">All Statuses</option>
              <option value="Critical">Critical</option>
              <option value="Low">Low</option>
              <option value="Healthy">Healthy</option>
            </select>
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-ink-mute absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
              <input
                type="search"
                aria-label="Search inventory item"
                placeholder="Search item or SKU..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-8 pr-3 py-2 rounded-xl border border-ink bg-canvas text-xs w-48"
              />
            </div>
          </div>
        </div>

        <div tabIndex={0} role="region" aria-labelledby="inv-table-caption" className="table-scroll-region">
          <table className="w-full text-left border-collapse text-sm">
            <caption id="inv-table-caption" className="sr-only">
              Medical inventory stock levels and depletion predictions
            </caption>
            <thead>
              <tr className="bg-canvas-soft text-[11px] font-bold uppercase tracking-wider text-ink-body">
                <th scope="col" className="py-3 px-3 rounded-l-xl">Item / SKU</th>
                <th scope="col" className="py-3 px-3">Category</th>
                <th scope="col" className="py-3 px-3">Stock vs Target</th>
                <th scope="col" className="py-3 px-3">Pred. Daily Use</th>
                <th scope="col" className="py-3 px-3">Days Remaining</th>
                <th scope="col" className="py-3 px-3">Lead / Reorder Pt</th>
                <th scope="col" className="py-3 px-3">Suggested Reorder</th>
                <th scope="col" className="py-3 px-3 rounded-r-xl">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-canvas-soft tabular-nums">
              {items.map((it) => {
                const fillPct = Math.min(100, Math.round((it.current_stock / Math.max(1, it.target_stock)) * 100));
                return (
                  <tr key={it.item_code} className="hover:bg-canvas-soft/40">
                    <th scope="row" className="py-3 px-3">
                      <div className="font-semibold text-ink">{it.name}</div>
                      <div className="text-[11px] font-normal text-ink-mute">
                        {it.item_code} · {it.primary_department}
                      </div>
                    </th>
                    <td className="py-3 px-3 text-xs">
                      <span className="px-2.5 py-1 rounded-full bg-canvas-soft font-semibold text-ink-body">
                        {it.category}
                      </span>
                    </td>
                    <td className="py-3 px-3 min-w-[140px]">
                      <div className="text-xs font-bold text-ink">
                        {it.current_stock} / {it.target_stock} {it.unit}
                      </div>
                      <div className="w-full h-2 rounded-full bg-canvas-soft mt-1 overflow-hidden">
                        <div
                          className={`h-full rounded-full ${
                            it.stock_status === 'Critical'
                              ? 'bg-semantic-negative'
                              : it.stock_status === 'Low'
                              ? 'bg-semantic-warning'
                              : 'bg-semantic-positive'
                          }`}
                          style={{ width: `${fillPct}%` }}
                        />
                      </div>
                    </td>
                    <td className="py-3 px-3">
                      <span className="font-semibold">{it.predicted_daily_usage}</span>
                      <span className="text-xs text-ink-mute ml-1">/{it.unit}</span>
                      {it.usage_trend_pct !== 0 && (
                        <div className={`text-[11px] ${it.usage_trend_pct > 10 ? 'text-semantic-warning-deep font-semibold' : 'text-ink-mute'}`}>
                          {it.usage_trend_pct > 0 ? `+${it.usage_trend_pct}%` : `${it.usage_trend_pct}%`} 7d trend
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-3">
                      <span className="font-black text-ink">
                        {it.days_remaining !== null ? `${it.days_remaining}d` : '∞'}
                      </span>
                      {it.predicted_depletion_date && (
                        <div className="text-[11px] text-ink-mute">Est. {it.predicted_depletion_date}</div>
                      )}
                    </td>
                    <td className="py-3 px-3 text-xs">
                      {it.supplier_lead_time_days}d lead · Pt {it.reorder_point}
                    </td>
                    <td className="py-3 px-3 font-bold text-ink">
                      {it.suggested_reorder_qty > 0 ? `${it.suggested_reorder_qty} ${it.unit}` : '—'}
                    </td>
                    <td className="py-3 px-3">
                      <StatusPill label={it.stock_status} tone={severityToTone(it.stock_status)} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}
