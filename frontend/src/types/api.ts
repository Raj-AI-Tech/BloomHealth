export interface Department {
  id: number;
  code: string;
  name: string;
  description: string;
  warning_occupancy_pct: number;
  critical_occupancy_pct: number;
  min_staff_morning: number;
  min_staff_evening: number;
  min_staff_night: number;
  avg_discharge_rate: number;
}

export interface DashboardKPIs {
  total_beds: number;
  operational_beds: number;
  occupied_beds: number;
  available_beds: number;
  cleaning_beds: number;
  maintenance_beds: number;
  current_occupancy_pct: number;
  expected_admissions_24h: number;
  projected_occupied_beds_24h: number;
  projected_occupancy_pct_24h: number;
  total_staff: number;
  available_staff: number;
  staffing_gaps_72h: number;
  inventory_total: number;
  inventory_healthy: number;
  inventory_warnings: number;
  inventory_critical: number;
  active_alerts_count: number;
  critical_alerts_count: number;
  pending_recommendations_count: number;
}

export interface DashboardResponse {
  is_synthetic: boolean;
  kpis: DashboardKPIs;
  admission_trend: Array<{
    date: string;
    actual_admissions: number | null;
    predicted_admissions: number | null;
    lower_bound: number | null;
    upper_bound: number | null;
    type: 'Historical' | 'Forecast';
  }>;
  bed_occupancy_trend: Array<{
    label: string;
    occupancy_pct: number;
    occupied_beds: number;
    capacity: number;
    threshold_pct: number;
  }>;
  department_demand: Array<{
    department_code: string;
    department_name: string;
    total_beds: number;
    operational_capacity: number;
    occupied_beds: number;
    available_beds: number;
    current_occupancy_pct: number;
    expected_admissions_24h: number;
    projected_occupancy_pct: number;
    potential_bed_gap: number;
    available_staff: number;
    staffing_gap_72h: number;
    risk_level: string;
  }>;
  resource_availability: {
    beds_available_pct: number;
    staff_available_pct: number;
    inventory_healthy_pct: number;
    shift_coverage_pct: number;
  };
  operational_alerts: AlertItem[];
  activity_feed: Array<{
    id: string;
    event_type: string;
    title: string;
    detail: string;
    timestamp: string;
    severity: string;
  }>;
}

export interface AdmissionHistoryResponse {
  is_synthetic: boolean;
  days: number;
  department_filter: string;
  daily_totals: Array<{
    date: string;
    admissions: number;
    emergency: number;
    scheduled: number;
    discharges: number;
    surge: boolean;
  }>;
  records: Array<{
    date: string;
    department_code: string;
    department_name: string;
    admission_count: number;
    emergency_count: number;
    scheduled_count: number;
    discharge_count: number;
    surge_flag: boolean;
  }>;
}

export interface AdmissionForecastResponse {
  is_synthetic: boolean;
  forecast_note: string;
  horizon_summary: Array<{
    horizon_hours: number;
    forecast_date: string;
    predicted_admissions: number;
    lower_bound: number;
    upper_bound: number;
    baseline_prediction: number;
  }>;
  forecasts: Array<{
    id: number;
    forecast_date: string;
    horizon_hours: number;
    department_code: string;
    department_name: string;
    predicted_admissions: number;
    lower_bound: number;
    upper_bound: number;
    baseline_prediction: number;
    historical_avg: number;
    model_name: string;
    model_version: string;
    generated_at: string;
  }>;
  evaluation: {
    model_name: string;
    model_version: string;
    trained_at: string;
    split_strategy: string;
    train_rows: number;
    test_rows: number;
    holdout_days: number;
    split_date: string;
    baseline_name: string;
    baseline_metrics: { mae: number; rmse: number; mape_pct: number };
    selected_model_metrics: { mae: number; rmse: number; mape_pct: number };
    candidate_models: Record<string, { mae: number; rmse: number; mape_pct: number }>;
    beats_baseline: boolean;
    mae_improvement_vs_baseline_pct: number;
    department_evaluation: Array<{
      department_code: string;
      ml_mae: number;
      baseline_mae: number;
      ml_rmse: number;
      beats_baseline: boolean;
    }>;
    holdout_comparison: Array<{
      date: string;
      actual: number;
      predicted: number;
      baseline: number;
    }>;
    feature_importances: Record<string, number>;
  };
}

export interface BedItem {
  id: number;
  bed_code: string;
  department_code: string;
  department_name: string;
  ward: string;
  bed_category: string;
  status: 'Available' | 'Occupied' | 'Reserved' | 'Cleaning' | 'Maintenance';
  notes: string | null;
  expected_turnover_hours: number;
  last_updated: string;
}

export interface BedListResponse {
  is_synthetic: boolean;
  summary: {
    total_beds: number;
    operational_beds: number;
    occupied_beds: number;
    available_beds: number;
    reserved_beds: number;
    cleaning_beds: number;
    maintenance_beds: number;
    occupancy_pct: number;
  };
  beds: BedItem[];
}

export interface BedForecastResponse {
  is_synthetic: boolean;
  formula: string;
  hospital_horizons: Array<{
    horizon_hours: number;
    operational_capacity: number;
    expected_admissions: number;
    expected_discharges: number;
    projected_occupancy: number;
    projected_occupancy_pct: number;
    potential_bed_gap: number;
  }>;
  departments: Array<{
    department_id: number;
    department_code: string;
    department_name: string;
    total_beds: number;
    operational_capacity: number;
    occupied_beds: number;
    available_beds: number;
    reserved_beds: number;
    cleaning_beds: number;
    maintenance_beds: number;
    current_occupancy_pct: number;
    warning_threshold_pct: number;
    critical_threshold_pct: number;
    horizons: Record<
      string,
      {
        forecast_date: string | null;
        expected_admissions: number;
        expected_discharges: number;
        projected_occupancy: number;
        projected_occupancy_pct: number;
        available_capacity: number;
        potential_bed_gap: number;
        risk_level: string;
      }
    >;
  }>;
}

export interface StaffMember {
  id: number;
  staff_code: string;
  full_name: string;
  department_code: string;
  department_name: string;
  role: string;
  qualification: string;
  preferred_shift: string;
  max_weekly_hours: number;
  assigned_hours_week: number;
  remaining_hours_week: number;
  is_available: boolean;
  leave_status: string;
  cross_trained_departments: string;
}

export interface StaffAvailabilityResponse {
  is_synthetic: boolean;
  assumption_note: string;
  summary: {
    total_staff: number;
    available_staff: number;
    currently_assigned: number;
    on_leave: number;
    required_slots_72h: number;
    filled_slots_72h: number;
    total_staffing_gap: number;
    shift_coverage_pct: number;
  };
  departments: Array<{
    department_code: string;
    department_name: string;
    total_staff: number;
    available_staff: number;
    on_leave: number;
    required_slots_next_72h: number;
    filled_slots_next_72h: number;
    staffing_gap_next_72h: number;
    coverage_pct: number;
  }>;
  upcoming_gaps: Array<{
    shift_id: number;
    shift_date: string;
    department_code: string;
    department_name: string;
    shift_type: string;
    required_staff: number;
    assigned_staff: number;
    gap: number;
    required_qualification: string;
  }>;
}

export interface ShiftSlot {
  id: number;
  shift_date: string;
  department_code: string;
  department_name: string;
  shift_type: string;
  duration_hours: number;
  required_staff: number;
  assigned_count: number;
  gap: number;
  required_qualification: string;
  assigned_staff: Array<{
    staff_id: number;
    staff_code: string;
    full_name: string;
    role: string;
    qualification: string;
    assignment_status: string;
    is_proposed: boolean;
  }>;
}

export interface InventoryItemForecast {
  item_id: number;
  item_code: string;
  name: string;
  category: string;
  unit: string;
  primary_department: string;
  current_stock: number;
  avg_daily_usage: number;
  predicted_daily_usage: number;
  usage_trend_pct: number;
  days_remaining: number | null;
  predicted_depletion_date: string | null;
  min_stock_threshold: number;
  safety_stock: number;
  target_stock: number;
  supplier_lead_time_days: number;
  effective_lead_time_days: number;
  reorder_point: number;
  suggested_reorder_qty: number;
  stock_status: 'Healthy' | 'Low' | 'Critical';
  risk_reasons: string[];
  recent_14d_usage: number[];
  last_updated: string;
}

export interface InventoryResponse {
  is_synthetic: boolean;
  admission_demand_multiplier: number;
  formulas: Record<string, string>;
  summary: {
    total_items: number;
    healthy_count: number;
    low_count: number;
    critical_count: number;
    at_risk_count: number;
    categories: Array<{ category: string; total: number; low: number; critical: number }>;
  };
  items: InventoryItemForecast[];
}

export interface AlertItem {
  id: number;
  dedupe_key: string;
  category: string;
  severity: 'Informational' | 'Warning' | 'Critical';
  title: string;
  description: string;
  source_module: string;
  evidence: Record<string, unknown>;
  department_code: string | null;
  department_name: string;
  status: 'Open' | 'Reviewed' | 'Resolved';
  generated_at: string;
  updated_at: string;
}

export interface RecommendationItem {
  id: number;
  recommendation_code: string;
  category: string;
  severity: string;
  department_code: string | null;
  department_name: string;
  title: string;
  problem_description: string;
  evidence: Record<string, unknown>;
  calculation_detail: string;
  suggested_action: string;
  expected_effect: string;
  confidence_note: string;
  decision_status: string;
  created_at: string;
  decisions: Array<{
    id: number;
    reviewer_name: string;
    decision: string;
    explanation: string | null;
    decided_at: string;
  }>;
}

export interface OptimizationRun {
  id: number;
  run_code: string;
  scenario_label: string;
  status: string;
  objective_value: number | null;
  unfilled_before: number;
  unfilled_after: number;
  reassignments_count: number;
  input_summary: Record<string, unknown>;
  result: {
    status: string;
    feasible: boolean;
    objective_value: number | null;
    unfilled_before: number;
    unfilled_after: number;
    reassignments_count: number;
    proposed_assignments: Array<{
      staff_id: number;
      staff_code: string;
      staff_name: string;
      home_department: string;
      qualification: string;
      shift_id: number;
      shift_date: string;
      department_code: string;
      shift_type: string;
      duration_hours: number;
      change_type: string;
    }>;
    changed_assignments: Array<{
      staff_id: number;
      staff_code: string;
      staff_name: string;
      home_department: string;
      qualification: string;
      shift_id: number;
      shift_date: string;
      department_code: string;
      shift_type: string;
      duration_hours: number;
      change_type: string;
    }>;
    unfilled_slots: Array<{
      shift_id: number;
      shift_date: string;
      department_code: string;
      shift_type: string;
      required_staff: number;
      assigned_staff: number;
      gap: number;
      eligible_pool_size: number;
      reason: string;
    }>;
    department_comparison: Array<{
      department_code: string;
      required: number;
      before_assigned: number;
      after_assigned: number;
      before_gap: number;
      after_gap: number;
    }>;
    constraint_violations: string[];
    explanation: string;
  };
  explanation: string;
  created_at: string;
}

export interface SimulationResult {
  run_code?: string;
  scenario_name?: string;
  is_simulated: boolean;
  notice: string;
  parameters: Record<string, unknown>;
  comparison: {
    normal: {
      expected_admissions: number;
      operational_beds: number;
      projected_occupied_beds: number;
      projected_occupancy_pct: number;
      capacity_gap: number;
      available_staff: number;
      staffing_gap_after_opt: number;
      inventory_items_at_risk: number;
    };
    crisis: {
      expected_admissions: number;
      operational_beds: number;
      projected_occupied_beds: number;
      projected_occupancy_pct: number;
      capacity_gap: number;
      available_staff: number;
      staffing_gap_after_opt: number;
      inventory_items_at_risk: number;
    };
    deltas: {
      admission_delta: number;
      occupancy_pct_delta: number;
      capacity_gap_delta: number;
      staffing_gap_delta: number;
      inventory_risk_delta: number;
    };
  };
  department_comparison: Array<{
    normal: {
      department_code: string;
      department_name: string;
      operational_capacity: number;
      expected_admissions: number;
      projected_occupancy: number;
      projected_occupancy_pct: number;
      bed_gap: number;
    };
    crisis: {
      department_code: string;
      department_name: string;
      operational_capacity: number;
      expected_admissions: number;
      projected_occupancy: number;
      projected_occupancy_pct: number;
      bed_gap: number;
    };
  }>;
  critical_inventory_items: Array<{
    item_code: string;
    name: string;
    current_stock: number;
    predicted_daily_usage: number;
    days_remaining: number | null;
    effective_lead_time_days: number;
    suggested_reorder_qty: number;
  }>;
  optimization_summary: {
    status: string;
    feasible: boolean;
    unfilled_before: number;
    unfilled_after: number;
    reassignments_count: number;
    explanation: string;
    changed_assignments: Array<{
      staff_name: string;
      home_department: string;
      department_code: string;
      shift_date: string;
      shift_type: string;
      change_type: string;
    }>;
  };
  simulated_alerts: Array<{
    severity: string;
    category: string;
    department: string;
    title: string;
    evidence: string;
  }>;
  simulated_recommendations: Array<{
    severity: string;
    department: string;
    title: string;
    calculation: string;
    suggested_action: string;
  }>;
}

export interface DepartmentThresholdPayload {
  warning_occupancy_pct: number;
  critical_occupancy_pct: number;
  min_staff_morning: number;
  min_staff_evening: number;
  min_staff_night: number;
}

export interface ReportsSummaryResponse {
  is_synthetic: boolean;
  report_window_days: number;
  admissions: AdmissionHistoryResponse['daily_totals'];
  forecasts: AdmissionForecastResponse['horizon_summary'];
  model_evaluation: AdmissionForecastResponse['evaluation'];
  bed_utilization: BedForecastResponse['departments'];
  staffing: StaffAvailabilityResponse;
  inventory: InventoryItemForecast[];
  inventory_summary: InventoryResponse['summary'];
  optimization_runs: OptimizationRun[];
  alerts_summary: Record<string, number>;
  alerts: AlertItem[];
  recommendations: RecommendationItem[];
}
