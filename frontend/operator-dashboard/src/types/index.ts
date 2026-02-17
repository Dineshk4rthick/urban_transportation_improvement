/**
 * TypeScript type definitions for the UTSP operator dashboard.
 */

export type TrainStatus = 'on_time' | 'delayed' | 'cancelled' | 'arrived' | 'departed';
export type BusStatus = 'en_route' | 'at_stop' | 'held' | 'rerouted' | 'out_of_service';
export type CrowdLevel = 'low' | 'moderate' | 'high' | 'critical';
export type ActionType = 'hold_bus' | 'release_bus' | 'reroute_bus' | 'short_loop_bus' | 'signal_priority' | 'update_eta' | 'crowd_advisory' | 'operator_alert';
export type ActionStatus = 'proposed' | 'approved' | 'executed' | 'rejected' | 'expired';
export type ActionImpact = 'low' | 'medium' | 'high' | 'critical';

export interface Train {
  id: string;
  train_number: string;
  line_name: string | null;
  origin: string | null;
  destination: string | null;
  scheduled_arrival: string;
  estimated_arrival: string | null;
  actual_arrival: string | null;
  delay_minutes: number;
  status: TrainStatus;
  platform: string | null;
  passenger_load: number | null;
  hub_id: string;
  last_updated: string;
}

export interface Bus {
  id: string;
  bus_number: string;
  route_id: string;
  route_name: string | null;
  status: BusStatus;
  latitude: number | null;
  longitude: number | null;
  heading: number | null;
  speed_kmh: number | null;
  current_stop: string | null;
  next_stop: string | null;
  eta_to_hub_minutes: number | null;
  scheduled_departure: string | null;
  passenger_count: number;
  capacity: number;
  is_held: boolean;
  hold_until: string | null;
  hold_reason: string | null;
  hub_id: string;
  last_updated: string;
}

export interface CrowdReading {
  id: string;
  hub_id: string;
  zone: string | null;
  density: number;
  level: CrowdLevel;
  estimated_count: number | null;
  capacity: number | null;
  source: string | null;
  timestamp: string;
}

export interface TrafficReading {
  id: string;
  hub_id: string;
  segment_id: string;
  segment_name: string | null;
  direction: string | null;
  congestion_level: number;
  average_speed_kmh: number | null;
  incident_reported: boolean;
  timestamp: string;
}

export interface SyncAction {
  id: string;
  hub_id: string;
  action_type: ActionType;
  impact: ActionImpact;
  status: ActionStatus;
  target_entity_type: string | null;
  target_entity_id: string | null;
  parameters: Record<string, any> | null;
  reason: string;
  rule_id: string | null;
  confidence: number | null;
  trigger_data: Record<string, any> | null;
  approved_by: string | null;
  executed_at: string | null;
  expires_at: string | null;
  created_at: string;
}

export interface HubSummary {
  train_count_expected: number;
  train_count_delayed: number;
  avg_train_delay_minutes: number;
  max_train_delay_minutes: number;
  bus_count_active: number;
  bus_count_held: number;
  avg_bus_eta_minutes: number;
  crowd_density_avg: number;
  crowd_density_max: number;
  crowd_level: CrowdLevel;
  traffic_congestion_avg: number;
  traffic_congestion_max: number;
  active_reports_count: number;
  active_actions_count: number;
  sync_status: 'normal' | 'alert' | 'critical';
}

export interface HubState {
  hub_id: string;
  timestamp: string;
  trains: Train[];
  buses: Bus[];
  crowd: CrowdReading[];
  traffic: TrafficReading[];
  active_actions: SyncAction[];
  active_reports: any[];
  summary: HubSummary;
}

export interface WSMessage {
  type: string;
  data: any;
  timestamp: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  role: string;
  expires_in: number;
}
