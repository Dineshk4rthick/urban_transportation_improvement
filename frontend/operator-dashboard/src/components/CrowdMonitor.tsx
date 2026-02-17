/**
 * Crowd density monitor – per-zone horizontal bar chart.
 */
import React from 'react';
import type { CrowdReading } from '../types';

interface Props {
  readings: CrowdReading[];
}

const levelColor = (level: string) => {
  switch (level) {
    case 'critical': return '#ef4444';
    case 'high': return '#f59e0b';
    case 'moderate': return '#3b82f6';
    case 'low': return '#22c55e';
    default: return '#94a3b8';
  }
};

export const CrowdMonitor: React.FC<Props> = ({ readings }) => {
  if (!readings.length) {
    return <div style={{ color: '#94a3b8', padding: '20px', textAlign: 'center' }}>No crowd data</div>;
  }

  const sorted = [...readings].sort((a, b) => b.density - a.density);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', padding: '8px' }}>
      {sorted.map((r) => (
        <div key={r.id} style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ width: '120px', color: '#e2e8f0', fontSize: '13px', flexShrink: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {r.zone ?? r.id}
          </div>
          <div style={{ flex: 1, background: '#0f172a', borderRadius: '6px', height: '22px', overflow: 'hidden', position: 'relative' }}>
            <div
              style={{
                width: `${Math.min(r.density * 100, 100)}%`,
                height: '100%',
                background: levelColor(r.level),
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
              {(r.density * 100).toFixed(0)}%
            </span>
          </div>
          <span
            style={{
              padding: '2px 8px',
              borderRadius: '12px',
              fontSize: '11px',
              fontWeight: 'bold',
              textTransform: 'uppercase',
              backgroundColor: levelColor(r.level) + '20',
              color: levelColor(r.level),
              flexShrink: 0,
            }}
          >
            {r.level}
          </span>
        </div>
      ))}
    </div>
  );
};
