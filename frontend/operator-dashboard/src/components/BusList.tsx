/**
 * Bus fleet list with hold/release actions.
 */
import React from 'react';
import type { Bus } from '../types';
import { holdBus, releaseBus } from '../services/api';

interface Props {
  buses: Bus[];
  onRefresh: () => void;
}

const statusColors: Record<string, string> = {
  en_route: '#22c55e',
  at_stop: '#3b82f6',
  held: '#f59e0b',
  rerouted: '#a855f7',
  out_of_service: '#94a3b8',
};

export const BusList: React.FC<Props> = ({ buses, onRefresh }) => {

  const handleHold = async (busId: string) => {
    try {
      await holdBus(busId, 5, 'Operator manual hold for passenger connection');
      onRefresh();
    } catch (err: any) {
      alert('Failed to hold bus: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleRelease = async (busId: string) => {
    try {
      await releaseBus(busId);
      onRefresh();
    } catch (err: any) {
      alert('Failed to release bus: ' + (err.response?.data?.detail || err.message));
    }
  };

  if (!buses.length) {
    return <div style={{ color: '#94a3b8', padding: '20px', textAlign: 'center' }}>No active buses</div>;
  }

  return (
    <div style={{ overflowX: 'auto' }}>
      <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '14px' }}>
        <thead>
          <tr style={{ borderBottom: '1px solid #334155' }}>
            <th style={thStyle}>Bus</th>
            <th style={thStyle}>Route</th>
            <th style={thStyle}>Status</th>
            <th style={thStyle}>ETA</th>
            <th style={thStyle}>Passengers</th>
            <th style={thStyle}>Speed</th>
            <th style={thStyle}>Current Stop</th>
            <th style={thStyle}>Actions</th>
          </tr>
        </thead>
        <tbody>
          {buses.map((bus) => (
            <tr key={bus.id} style={{
              borderBottom: '1px solid #1e293b',
              backgroundColor: bus.is_held ? '#f59e0b10' : 'transparent',
            }}>
              <td style={tdStyle}><strong>{bus.bus_number}</strong></td>
              <td style={tdStyle}>{bus.route_name || bus.route_id}</td>
              <td style={tdStyle}>
                <span style={{
                  display: 'inline-block',
                  padding: '2px 8px',
                  borderRadius: '12px',
                  backgroundColor: statusColors[bus.status] + '20',
                  color: statusColors[bus.status],
                  fontSize: '12px',
                  fontWeight: 'bold',
                  textTransform: 'uppercase',
                }}>
                  {bus.status.replace('_', ' ')}
                </span>
              </td>
              <td style={tdStyle}>
                {bus.eta_to_hub_minutes != null
                  ? `${bus.eta_to_hub_minutes.toFixed(0)} min`
                  : '-'}
              </td>
              <td style={tdStyle}>
                {bus.passenger_count}/{bus.capacity}
              </td>
              <td style={tdStyle}>
                {bus.speed_kmh != null ? `${bus.speed_kmh.toFixed(0)} km/h` : '-'}
              </td>
              <td style={tdStyle}>{bus.current_stop || '-'}</td>
              <td style={tdStyle}>
                {bus.is_held ? (
                  <button
                    onClick={() => handleRelease(bus.id)}
                    style={{
                      padding: '4px 12px',
                      borderRadius: '6px',
                      border: 'none',
                      backgroundColor: '#22c55e',
                      color: 'white',
                      cursor: 'pointer',
                      fontSize: '12px',
                    }}
                  >
                    Release
                  </button>
                ) : (
                  <button
                    onClick={() => handleHold(bus.id)}
                    style={{
                      padding: '4px 12px',
                      borderRadius: '6px',
                      border: 'none',
                      backgroundColor: '#f59e0b',
                      color: 'white',
                      cursor: 'pointer',
                      fontSize: '12px',
                    }}
                  >
                    Hold
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

const thStyle: React.CSSProperties = {
  textAlign: 'left',
  padding: '10px 12px',
  color: '#94a3b8',
  fontSize: '11px',
  textTransform: 'uppercase',
  fontWeight: 600,
};

const tdStyle: React.CSSProperties = {
  padding: '10px 12px',
  color: '#e2e8f0',
};
