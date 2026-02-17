/**
 * Train status list component.
 */
import React from 'react';
import type { Train } from '../types';

interface Props {
  trains: Train[];
}

const statusColors: Record<string, string> = {
  on_time: '#22c55e',
  delayed: '#f59e0b',
  cancelled: '#ef4444',
  arrived: '#3b82f6',
  departed: '#94a3b8',
};

export const TrainList: React.FC<Props> = ({ trains }) => {
  if (!trains.length) {
    return <div style={{ color: '#94a3b8', padding: '20px', textAlign: 'center' }}>No trains in window</div>;
  }

  return (
    <div style={{ overflowX: 'auto' }}>
      <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '14px' }}>
        <thead>
          <tr style={{ borderBottom: '1px solid #334155' }}>
            <th style={thStyle}>Train</th>
            <th style={thStyle}>Line</th>
            <th style={thStyle}>Destination</th>
            <th style={thStyle}>Platform</th>
            <th style={thStyle}>Scheduled</th>
            <th style={thStyle}>ETA</th>
            <th style={thStyle}>Delay</th>
            <th style={thStyle}>Status</th>
            <th style={thStyle}>Load</th>
          </tr>
        </thead>
        <tbody>
          {trains.map((train) => (
            <tr key={train.id} style={{ borderBottom: '1px solid #1e293b' }}>
              <td style={tdStyle}><strong>{train.train_number}</strong></td>
              <td style={tdStyle}>{train.line_name || '-'}</td>
              <td style={tdStyle}>{train.destination || '-'}</td>
              <td style={tdStyle}>{train.platform || '-'}</td>
              <td style={tdStyle}>{new Date(train.scheduled_arrival).toLocaleTimeString()}</td>
              <td style={tdStyle}>
                {train.estimated_arrival
                  ? new Date(train.estimated_arrival).toLocaleTimeString()
                  : '-'}
              </td>
              <td style={{
                ...tdStyle,
                color: train.delay_minutes > 0 ? '#f59e0b' : '#22c55e',
                fontWeight: train.delay_minutes > 0 ? 'bold' : 'normal',
              }}>
                {train.delay_minutes > 0 ? `+${train.delay_minutes} min` : 'On time'}
              </td>
              <td style={tdStyle}>
                <span style={{
                  display: 'inline-block',
                  padding: '2px 8px',
                  borderRadius: '12px',
                  backgroundColor: statusColors[train.status] + '20',
                  color: statusColors[train.status],
                  fontSize: '12px',
                  fontWeight: 'bold',
                  textTransform: 'uppercase',
                }}>
                  {train.status.replace('_', ' ')}
                </span>
              </td>
              <td style={tdStyle}>
                {train.passenger_load != null ? (
                  <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <div style={{
                      width: '40px', height: '6px', backgroundColor: '#334155',
                      borderRadius: '3px', overflow: 'hidden',
                    }}>
                      <div style={{
                        width: `${train.passenger_load * 100}%`,
                        height: '100%',
                        backgroundColor: train.passenger_load > 0.8 ? '#ef4444' : '#22c55e',
                        borderRadius: '3px',
                      }} />
                    </div>
                    <span style={{ fontSize: '11px', color: '#94a3b8' }}>
                      {(train.passenger_load * 100).toFixed(0)}%
                    </span>
                  </div>
                ) : '-'}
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
