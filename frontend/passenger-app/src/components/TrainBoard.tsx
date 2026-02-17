/**
 * Train arrivals board – passenger-facing, mobile-friendly.
 */
import React from 'react';
import type { PassengerTrainInfo } from '../services/api';

interface Props {
  trains: PassengerTrainInfo[];
}

const statusColor = (status: string) => {
  switch (status) {
    case 'on_time': return '#22c55e';
    case 'delayed': return '#f59e0b';
    case 'arrived': return '#3b82f6';
    case 'departed': return '#64748b';
    default: return '#94a3b8';
  }
};

export const TrainBoard: React.FC<Props> = ({ trains }) => {
  if (!trains.length) {
    return <div style={{ color: '#94a3b8', padding: '20px', textAlign: 'center' }}>No upcoming trains</div>;
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
      {trains.map((t) => (
        <div
          key={t.train_number}
          style={{
            background: '#1e293b',
            borderRadius: '12px',
            padding: '14px 16px',
            borderLeft: `4px solid ${statusColor(t.status)}`,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <div style={{ fontSize: '15px', fontWeight: 'bold', color: '#e2e8f0' }}>
                {t.line_name ?? 'Unknown'} – {t.destination ?? ''}
              </div>
              <div style={{ color: '#94a3b8', fontSize: '12px', marginTop: '2px' }}>
                {t.train_number}{t.platform ? ` • Platform ${t.platform}` : ''}
              </div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#e2e8f0' }}>
                {t.estimated_arrival
                  ? new Date(t.estimated_arrival).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                  : new Date(t.scheduled_arrival).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </div>
              {t.delay_minutes > 0 && (
                <div style={{ color: '#f59e0b', fontSize: '12px', fontWeight: 'bold' }}>
                  +{t.delay_minutes} min late
                </div>
              )}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};
