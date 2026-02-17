/**
 * API service layer for the operator dashboard.
 */
import axios from 'axios';
import type { HubState, HubSummary, Train, Bus, SyncAction, AuthTokens } from '../types';

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 15000,
});

// Attach token to all requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('utsp_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 responses
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('utsp_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// ── Auth ──────────────────────────────────────────────────────────

export async function login(username: string, password: string): Promise<AuthTokens> {
  const { data } = await api.post('/auth/login', { username, password });
  return data;
}

// ── Hub State ────────────────────────────────────────────────────

export async function getHubState(): Promise<HubState> {
  const { data } = await api.get('/hub/state');
  return data;
}

export async function getHubSummary(): Promise<HubSummary> {
  const { data } = await api.get('/hub/summary');
  return data;
}

// ── Trains ───────────────────────────────────────────────────────

export async function getTrains(windowHours = 2): Promise<Train[]> {
  const { data } = await api.get('/trains/', { params: { window_hours: windowHours } });
  return data;
}

export async function getDelayedTrains(): Promise<Train[]> {
  const { data } = await api.get('/trains/delayed');
  return data;
}

// ── Buses ────────────────────────────────────────────────────────

export async function getBuses(): Promise<Bus[]> {
  const { data } = await api.get('/buses/');
  return data;
}

export async function holdBus(busId: string, holdMinutes: number, reason: string): Promise<Bus> {
  const { data } = await api.post('/buses/hold', {
    bus_id: busId,
    hold_minutes: holdMinutes,
    reason,
  });
  return data;
}

export async function releaseBus(busId: string): Promise<Bus> {
  const { data } = await api.post(`/buses/${busId}/release`);
  return data;
}

// ── Actions ──────────────────────────────────────────────────────

export async function getActiveActions(): Promise<SyncAction[]> {
  const { data } = await api.get('/actions/');
  return data;
}

export async function getPendingApprovals(): Promise<SyncAction[]> {
  const { data } = await api.get('/actions/pending');
  return data;
}

export async function approveAction(actionId: string, approved: boolean, comment?: string): Promise<SyncAction> {
  const { data } = await api.post(`/actions/${actionId}/approve`, {
    approved,
    comment,
  });
  return data;
}

export async function getActionHistory(limit = 50): Promise<SyncAction[]> {
  const { data } = await api.get('/actions/history', { params: { limit } });
  return data;
}

// ── Crowd ────────────────────────────────────────────────────────

export async function getCrowdReadings() {
  const { data } = await api.get('/crowd/');
  return data;
}

// ── Traffic ──────────────────────────────────────────────────────

export async function getTrafficReadings() {
  const { data } = await api.get('/traffic/');
  return data;
}

// ── Aliases used by DashboardPage ─────────────────────────────
export const fetchHubState = getHubState;
export const fetchTrains = getTrains;
export const fetchBuses = getBuses;
export const fetchCrowdReadings = getCrowdReadings;
export const fetchTrafficReadings = getTrafficReadings;
export const fetchPendingActions = getPendingApprovals;

export default api;
