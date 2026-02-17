/**
 * Passenger-facing API service – public endpoints, no auth required.
 */
import axios from 'axios';

const api = axios.create({ baseURL: '/api/v1' });

export interface PassengerETA {
  hub_id: string;
  trains: PassengerTrainInfo[];
  buses: PassengerBusInfo[];
  crowd_level: string;
  advisories: string[];
  updated_at: string;
}

export interface PassengerTrainInfo {
  train_number: string;
  line_name: string | null;
  destination: string | null;
  platform: string | null;
  scheduled_arrival: string;
  estimated_arrival: string | null;
  delay_minutes: number;
  status: string;
}

export interface PassengerBusInfo {
  bus_number: string;
  route_name: string | null;
  eta_minutes: number | null;
  status: string;
  is_held: boolean;
  crowd_level: string;
}

export interface CrowdReportPayload {
  zone_id: string;
  category: string;
  severity: number;
  description?: string;
  latitude?: number;
  longitude?: number;
}

export async function fetchPassengerETA(): Promise<PassengerETA> {
  const { data } = await api.get('/passenger/eta');
  return data;
}

export async function submitCrowdReport(payload: CrowdReportPayload): Promise<void> {
  await api.post('/reports/', payload);
}
