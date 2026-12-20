import axios, { AxiosError } from 'axios';
import type {
  AdmissionForecastResponse,
  AdmissionHistoryResponse,
  AlertItem,
  BedForecastResponse,
  BedItem,
  BedListResponse,
  DashboardResponse,
  Department,
  DepartmentThresholdPayload,
  InventoryResponse,
  OptimizationRun,
  RecommendationItem,
  ReportsSummaryResponse,
  ShiftSlot,
  SimulationResult,
  StaffAvailabilityResponse,
  StaffMember,
} from '../types/api';

export function getApiErrorMessage(err: unknown, fallback: string): string {
  if (err instanceof AxiosError) {
    const detail = (err.response?.data as { detail?: string } | undefined)?.detail;
    if (typeof detail === 'string' && detail.trim()) return detail;
  }
  if (err instanceof Error && err.message) return err.message;
  return fallback;
}

const TOKEN_KEY = 'bloomhealth_demo_token';
const USER_KEY = 'bloomhealth_demo_user';

export function resolveApiBaseUrl(rawUrl?: string): string {
  const cleaned = rawUrl?.trim().replace(/\/+$/, '');
  if (!cleaned) return '/api';
  return cleaned.endsWith('/api') ? cleaned : `${cleaned}/api`;
}

export const API_BASE_URL = resolveApiBaseUrl(
  import.meta.env.VITE_API_URL as string | undefined
);

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    const reqUrl = error.config?.url ?? '';
    if (error.response?.status === 401 && !reqUrl.includes('/auth/login') && localStorage.getItem(TOKEN_KEY)) {
      clearDemoAuth();
    }
    return Promise.reject(error);
  }
);

export function getStoredUser(): { email: string; full_name: string; role: string } | null {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function clearDemoAuth(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export async function loginDemoAdmin(email: string, password: string) {
  const { data } = await api.post('/auth/login', { email, password });
  localStorage.setItem(TOKEN_KEY, data.access_token);
  localStorage.setItem(USER_KEY, JSON.stringify(data.user));
  return data;
}

export async function fetchDashboard(): Promise<DashboardResponse> {
  const { data } = await api.get<DashboardResponse>('/dashboard');
  return data;
}

export async function fetchDepartments(): Promise<{ departments: Department[] }> {
  const { data } = await api.get('/departments');
  return data;
}

export async function updateDepartmentThresholds(
  departmentId: number,
  payload: DepartmentThresholdPayload
) {
  const { data } = await api.patch(`/departments/${departmentId}/thresholds`, payload);
  return data;
}

export async function fetchAdmissionHistory(department = 'ALL', days = 60): Promise<AdmissionHistoryResponse> {
  const { data } = await api.get<AdmissionHistoryResponse>('/admissions/history', {
    params: { department, days },
  });
  return data;
}

export async function fetchAdmissionForecast(
  department = 'ALL',
  horizonHours = 72
): Promise<AdmissionForecastResponse> {
  const { data } = await api.get<AdmissionForecastResponse>('/admissions/forecast', {
    params: { department, horizon_hours: horizonHours },
  });
  return data;
}

export async function refreshAdmissionForecast(retrain = false): Promise<AdmissionForecastResponse> {
  const { data } = await api.post<AdmissionForecastResponse>('/admissions/forecast/refresh', null, {
    params: { retrain },
  });
  return data;
}

export async function fetchBeds(department = 'ALL', status = 'ALL', search = ''): Promise<BedListResponse> {
  const { data } = await api.get<BedListResponse>('/beds', {
    params: { department, status, search: search || undefined },
  });
  return data;
}

export async function fetchBedForecast(): Promise<BedForecastResponse> {
  const { data } = await api.get<BedForecastResponse>('/beds/forecast');
  return data;
}

export async function updateBedStatus(
  bedId: number,
  status: BedItem['status'],
  notes?: string
): Promise<BedItem> {
  const { data } = await api.patch<BedItem>(`/beds/${bedId}/status`, { status, notes });
  return data;
}

export async function fetchStaff(
  department = 'ALL',
  role = 'ALL',
  availableOnly = false,
  search = ''
): Promise<{ count: number; assumption_note: string; staff: StaffMember[] }> {
  const { data } = await api.get('/staff', {
    params: { department, role, available_only: availableOnly, search: search || undefined },
  });
  return data;
}

export async function fetchStaffAvailability(): Promise<StaffAvailabilityResponse> {
  const { data } = await api.get<StaffAvailabilityResponse>('/staff/availability');
  return data;
}

export async function fetchStaffShifts(days = 5, department = 'ALL'): Promise<{ shifts: ShiftSlot[] }> {
  const { data } = await api.get('/staff/shifts', { params: { days, department } });
  return data;
}

export async function fetchInventory(category = 'ALL', status = 'ALL', search = ''): Promise<InventoryResponse> {
  const { data } = await api.get<InventoryResponse>('/inventory', {
    params: { category, status, search: search || undefined },
  });
  return data;
}

export async function fetchAlerts(
  category = 'ALL',
  severity = 'ALL',
  status = 'ALL'
): Promise<{ summary: Record<string, number>; alerts: AlertItem[] }> {
  const { data } = await api.get('/alerts', { params: { category, severity, status } });
  return data;
}

export async function updateAlertStatus(alertId: number, status: 'Open' | 'Reviewed' | 'Resolved') {
  const { data } = await api.patch(`/alerts/${alertId}/status`, { status });
  return data;
}

export async function fetchRecommendations(status = 'ALL', category = 'ALL'): Promise<{
  human_review_notice: string;
  recommendations: RecommendationItem[];
  decision_history: Array<{
    id: number;
    recommendation_id: number;
    reviewer_name: string;
    decision: string;
    explanation: string | null;
    decided_at: string;
  }>;
}> {
  const { data } = await api.get('/recommendations', { params: { status, category } });
  return data;
}

export async function submitRecommendationDecision(
  recommendationId: number,
  decision: 'Approved' | 'Rejected' | 'Resolved',
  explanation?: string,
  reviewerName?: string
) {
  const { data } = await api.post(`/recommendations/${recommendationId}/decision`, {
    decision,
    explanation,
    reviewer_name: reviewerName,
  });
  return data;
}

export async function fetchOptimizationRuns(): Promise<{ runs: OptimizationRun[] }> {
  const { data } = await api.get('/optimization/runs');
  return data;
}

export async function runOptimization(payload: {
  scenario_label: string;
  horizon_days: number;
  allow_slack: boolean;
  apply_proposed: boolean;
}): Promise<OptimizationRun> {
  const { data } = await api.post<OptimizationRun>('/optimization/run', payload);
  return data;
}

export async function runSimulation(payload: {
  scenario_name: string;
  admission_increase_pct: number;
  emergency_surge_pct: number;
  bed_capacity_reduction_pct: number;
  staff_unavailable_pct: number;
  supplier_delay_days: number;
  target_department: string;
  department_demand_boost_pct: number;
}): Promise<SimulationResult> {
  const { data } = await api.post<SimulationResult>('/simulation/run', payload);
  return data;
}

export async function fetchSimulationHistory(): Promise<{
  runs: Array<{
    id: number;
    run_code: string;
    scenario_name: string;
    parameters: Record<string, unknown>;
    comparison: SimulationResult['comparison'];
    created_at: string;
  }>;
}> {
  const { data } = await api.get('/simulation/history');
  return data;
}

export async function fetchReportsSummary(days = 30): Promise<ReportsSummaryResponse> {
  const { data } = await api.get<ReportsSummaryResponse>('/reports/summary', { params: { days } });
  return data;
}

export async function fetchSettings(): Promise<{
  settings: Array<{ key: string; value: string; description: string; updated_at: string }>;
}> {
  const { data } = await api.get('/settings');
  return data;
}

export async function updateSettings(updates: Record<string, string>) {
  const { data } = await api.patch('/settings', { updates });
  return data;
}
