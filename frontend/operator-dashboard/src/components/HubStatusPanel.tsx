/**
 * Hub Status Summary: key performance indicators at a glance.
 */
import React from 'react';
import type { HubSummary } from '../types';

interface Props {
  summary: HubSummary | null;
}

function getStatusColor(status: string): string {
  switch (status) {
    case 'critical': return '#ef4444';
    case 'alert': return '#f59e0b';
    default: return '#22c55e';
  }
}

function getCrowdColor(level: string): string {
  switch (level) {
    case 'critical': return '#ef4444';
    case 'high': return '#f59e0b';
    case 'moderate': return '#3b82f6';
    default: return '#22c55e';
  }
}

export const HubStatusPanel: React.FC<Props> = ({ summary }) => {
  if (!summary) return <div style={{ color: '#94a3b8', padding: '20px', textAlign: 'center' }}>Loading hub status…</div>;
  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
      gap: '16px',
      padding: '16px',
    }}>
      {/* Sync Status */}
      <div style={{
        background: '#1e293b',
        borderRadius: '12px',
        padding: '20px',
        borderLeft: `4px solid ${getStatusColor(summary.sync_status)}`,
      }}>
        <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>
          Sync Status
        </div>
        <div style={{
          fontSize: '24px',
          fontWeight: 'bold',
          color: getStatusColor(summary.sync_status),
          textTransform: 'uppercase',
        }}>
          {summary.sync_status}
        </div>
      </div>

      {/* Trains */}
      <div style={{ background: '#1e293b', borderRadius: '12px', padding: '20px' }}>
        <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>
          Trains
        </div>
        <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#e2e8f0' }}>
          {summary.train_count_expected}
          {summary.train_count_delayed > 0 && (
            <span style={{ color: '#f59e0b', fontSize: '14px', marginLeft: '8px' }}>
              ({summary.train_count_delayed} delayed)
            </span>
          )}
        </div>
        {summary.max_train_delay_minutes > 0 && (
          <div style={{ color: '#f59e0b', fontSize: '12px' }}>
            Max delay: {summary.max_train_delay_minutes} min
          </div>
        )}
      </div>

      {/* Buses */}
      <div style={{ background: '#1e293b', borderRadius: '12px', padding: '20px' }}>
        <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>
          Buses
        </div>
        <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#e2e8f0' }}>
          {summary.bus_count_active}
          {summary.bus_count_held > 0 && (
            <span style={{ color: '#f59e0b', fontSize: '14px', marginLeft: '8px' }}>
              ({summary.bus_count_held} held)
            </span>
          )}
        </div>
        <div style={{ color: '#94a3b8', fontSize: '12px' }}>
          Avg ETA: {summary.avg_bus_eta_minutes.toFixed(1)} min
        </div>
      </div>

      {/* Crowd */}
      <div style={{ background: '#1e293b', borderRadius: '12px', padding: '20px' }}>
        <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>
          Crowd Level
        </div>
        <div style={{
          fontSize: '24px',
          fontWeight: 'bold',
          color: getCrowdColor(summary.crowd_level),
          textTransform: 'uppercase',
        }}>
          {summary.crowd_level}
        </div>
        <div style={{ color: '#94a3b8', fontSize: '12px' }}>
          Avg: {(summary.crowd_density_avg * 100).toFixed(0)}% | Max: {(summary.crowd_density_max * 100).toFixed(0)}%
        </div>
      </div>

      {/* Traffic */}
      <div style={{ background: '#1e293b', borderRadius: '12px', padding: '20px' }}>
        <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>
          Traffic
        </div>
        <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#e2e8f0' }}>
          {(summary.traffic_congestion_avg * 100).toFixed(0)}%
        </div>
        <div style={{ color: '#94a3b8', fontSize: '12px' }}>
          Max congestion: {(summary.traffic_congestion_max * 100).toFixed(0)}%
        </div>
      </div>

      {/* Actions */}
      <div style={{ background: '#1e293b', borderRadius: '12px', padding: '20px' }}>
        <div style={{ color: '#94a3b8', fontSize: '12px', textTransform: 'uppercase' }}>
          Active Actions
        </div>
        <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#e2e8f0' }}>
          {summary.active_actions_count}
        </div>
        <div style={{ color: '#94a3b8', fontSize: '12px' }}>
          Reports: {summary.active_reports_count}
        </div>
      </div>
    </div>
  );
};
