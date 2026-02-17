/**
 * Traffic congestion overview – per-segment congestion bars + incident badges.
 */
import React from 'react';
import type { TrafficReading } from '../types';

interface Props {
  readings: TrafficReading[];
}

const congestionColor = (level: number) => {
  if (level >= 0.85) return '#ef4444';
  if (level >= 0.65) return '#f59e0b';
  if (level >= 0.4) return '#3b82f6';
  return '#22c55e';
};

export const TrafficView: React.FC<Props> = ({ readings }) => {
  if (!readings.length) {
    return <div style={{ color: '#94a3b8', padding: '20px', textAlign: 'center' }}>No traffic data</div>;
  }

  const sorted = [...readings].sort((a, b) => b.congestion_level - a.congestion_level);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', padding: '8px' }}>
      {sorted.map((t) => (
        <div key={t.segment_id} style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ width: '130px', color: '#e2e8f0', fontSize: '13px', flexShrink: 0 }}>
            {t.segment_id}
          </div>
          <div style={{ flex: 1, background: '#0f172a', borderRadius: '6px', height: '22px', overflow: 'hidden', position: 'relative' }}>
            <div
              style={{
                width: `${Math.min(t.congestion_level * 100, 100)}%`,
                height: '100%',
                background: congestionColor(t.congestion_level),
                borderRadius: '6px',
                transition: 'width 0.5s',
              }}
            />
            <span style={{
              position: 'absolute',
              right: '8px',
              top: '50%',
              transform: 'translateY(-50%)',
              fontSize: '11px',
              color: '#e2e8f0',
              fontWeight: 'bold',
            }}>
              {(t.congestion_level * 100).toFixed(0)}%
            </span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0, minWidth: '70px' }}>
            <span style={{ color: '#94a3b8', fontSize: '12px' }}>
              {t.average_speed_kmh?.toFixed(0) ?? '–'} km/h
            </span>
            {t.incident_reported && (
              <span style={{
                padding: '2px 6px',
                borderRadius: '12px',
                fontSize: '10px',
                fontWeight: 'bold',
                backgroundColor: '#ef444420',
                color: '#ef4444',
              }}>
                INCIDENT
              </span>
            )}
          </div>
        </div>
      ))}
    </div>
  );
};
