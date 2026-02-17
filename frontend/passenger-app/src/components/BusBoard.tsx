/**
 * Bus ETAs – passenger-facing, mobile-friendly cards.
 */
import React from 'react';
import type { PassengerBusInfo } from '../services/api';

interface Props {
  buses: PassengerBusInfo[];
}

const statusText = (status: string) => {
  switch (status) {
    case 'en_route': return 'En Route';
    case 'held': return 'Held at Hub';
    case 'at_stop': return 'At Stop';
    case 'rerouted': return 'Rerouted';
    case 'out_of_service': return 'Not in Service';
    default: return status;
  }
};

const statusColor = (status: string) => {
  switch (status) {
    case 'en_route': return '#22c55e';
    case 'held': return '#f59e0b';
    case 'at_stop': return '#3b82f6';
    case 'rerouted': return '#a855f7';
    default: return '#94a3b8';
  }
};

const crowdLevelColor = (level: string) => {
  switch (level) {
    case 'high': return '#ef4444';
    case 'moderate': return '#f59e0b';
    default: return '#22c55e';
  }
};

export const BusBoard: React.FC<Props> = ({ buses }) => {
  if (!buses.length) {
    return <div style={{ color: '#94a3b8', padding: '20px', textAlign: 'center' }}>No buses available</div>;
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
      {buses.map((b) => (
        <div
          key={b.bus_number}
          style={{
            background: '#1e293b',
            borderRadius: '12px',
            padding: '14px 16px',
            borderLeft: `4px solid ${statusColor(b.status)}`,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <div style={{ fontSize: '15px', fontWeight: 'bold', color: '#e2e8f0' }}>
                {b.route_name ?? b.bus_number}
              </div>
              <div style={{
                color: statusColor(b.status),
                fontSize: '12px',
                fontWeight: 'bold',
                marginTop: '2px',
              }}>
                {statusText(b.status)}
                {b.is_held && ' ⏸'}
              </div>
            </div>
            <div style={{ textAlign: 'right' }}>
              {b.eta_minutes !== null ? (
                <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#e2e8f0' }}>
                  {Math.round(b.eta_minutes)} min
                </div>
              ) : (
                <div style={{ fontSize: '16px', color: '#64748b' }}>—</div>
              )}
            </div>
          </div>
          <div style={{ marginTop: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{
              padding: '2px 8px',
              borderRadius: '12px',
              fontSize: '11px',
              fontWeight: 'bold',
              textTransform: 'uppercase',
              backgroundColor: crowdLevelColor(b.crowd_level) + '20',
              color: crowdLevelColor(b.crowd_level),
            }}>
              {b.crowd_level}
            </span>
          </div>
        </div>
      ))}
    </div>
  );
};
