/**
 * Passenger home page – live arrivals board with ETA polling.
 */
import React, { useState, useEffect, useCallback } from 'react';
import { TrainBoard } from '../components/TrainBoard';
import { BusBoard } from '../components/BusBoard';
import { ReportForm } from '../components/ReportForm';
import { fetchPassengerETA, type PassengerETA } from '../services/api';

type View = 'trains' | 'buses' | 'report';

const crowdColor = (level: string) => {
  switch (level) {
    case 'critical': return '#ef4444';
    case 'high': return '#f59e0b';
    case 'moderate': return '#3b82f6';
    default: return '#22c55e';
  }
};

export const HomePage: React.FC = () => {
  const [view, setView] = useState<View>('trains');
  const [data, setData] = useState<PassengerETA | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

  const refresh = useCallback(async () => {
    try {
      const res = await fetchPassengerETA();
      setData(res);
      setLastUpdate(new Date());
    } catch {
      // silent
    }
  }, []);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 8000);
    return () => clearInterval(id);
  }, [refresh]);

  const tabStyle = (v: View): React.CSSProperties => ({
    flex: 1,
    padding: '10px',
    border: 'none',
    borderBottom: view === v ? '3px solid #3b82f6' : '3px solid transparent',
    backgroundColor: 'transparent',
    color: view === v ? '#e2e8f0' : '#64748b',
    cursor: 'pointer',
    fontWeight: view === v ? 'bold' : 'normal',
    fontSize: '14px',
  });

  return (
    <div style={{ minHeight: '100vh', background: '#0f172a', color: '#e2e8f0', maxWidth: '480px', margin: '0 auto' }}>
      {/* Header */}
      <header style={{
        padding: '16px 20px',
        background: '#1e293b',
        borderBottom: '1px solid #334155',
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h1 style={{ margin: 0, fontSize: '18px' }}>UTSP Live Arrivals</h1>
            <span style={{ color: '#94a3b8', fontSize: '11px' }}>
              {data?.hub_id ?? 'CMBT Hub'} • Updated {lastUpdate.toLocaleTimeString()}
            </span>
          </div>
          {data && data.advisories.length > 0 && (
            <div style={{ textAlign: 'right' }}>
              <div style={{
                padding: '2px 10px',
                borderRadius: '12px',
                fontSize: '11px',
                fontWeight: 'bold',
                textTransform: 'uppercase',
                backgroundColor: '#f59e0b20',
                color: '#f59e0b',
              }}>
                {data.advisories.length} advisory
              </div>
            </div>
          )}
        </div>
        {/* Crowd level strip */}
        {data && (
          <div style={{
            marginTop: '10px',
            padding: '8px 12px',
            background: '#0f172a',
            borderRadius: '8px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            fontSize: '12px',
          }}>
            <span style={{ color: '#94a3b8' }}>Hub crowd:</span>
            <span style={{
              fontWeight: 'bold',
              color: crowdColor(data.crowd_level),
            }}>
              {data.crowd_level.toUpperCase()}
            </span>
          </div>
        )}
      </header>

      {/* Tabs */}
      <nav style={{ display: 'flex', background: '#1e293b' }}>
        <button style={tabStyle('trains')} onClick={() => setView('trains')}>
          Trains
        </button>
        <button style={tabStyle('buses')} onClick={() => setView('buses')}>
          Buses
        </button>
        <button style={tabStyle('report')} onClick={() => setView('report')}>
          Report
        </button>
      </nav>

      {/* Content */}
      <main style={{ padding: '16px' }}>
        {view === 'trains' && <TrainBoard trains={data?.trains ?? []} />}
        {view === 'buses' && <BusBoard buses={data?.buses ?? []} />}
        {view === 'report' && (
          <div style={{ background: '#1e293b', borderRadius: '12px', padding: '16px' }}>
            <h2 style={{ fontSize: '16px', marginBottom: '12px' }}>Report a Condition</h2>
            <ReportForm />
          </div>
        )}
      </main>
    </div>
  );
};
