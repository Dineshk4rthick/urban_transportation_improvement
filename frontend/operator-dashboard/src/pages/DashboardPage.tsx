/**
 * Main operator dashboard page – assembles all panels, tabs, and map.
 */
import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useStore } from '../store';
import { HubStatusPanel } from '../components/HubStatusPanel';
import { TrainList } from '../components/TrainList';
import { BusList } from '../components/BusList';
import { ActionQueue } from '../components/ActionQueue';
import { CrowdMonitor } from '../components/CrowdMonitor';
import { TrafficView } from '../components/TrafficView';
import {
  fetchHubState,
  fetchTrains,
  fetchBuses,
  fetchCrowdReadings,
  fetchTrafficReadings,
  fetchPendingActions,
} from '../services/api';
import type { Train, Bus, CrowdReading, TrafficReading, SyncAction, HubState } from '../types';

const TABS = ['Overview', 'Trains', 'Buses', 'Crowd', 'Traffic', 'Actions'] as const;
type Tab = typeof TABS[number];

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const doLogout = useStore((s) => s.logout);
  const role = useStore((s) => s.role);

  const logout = () => {
    doLogout();
    navigate('/login', { replace: true });
  };

  const [activeTab, setActiveTab] = useState<Tab>('Overview');
  const [hubState, setHubState] = useState<HubState | null>(null);
  const [trains, setTrains] = useState<Train[]>([]);
  const [buses, setBuses] = useState<Bus[]>([]);
  const [crowd, setCrowd] = useState<CrowdReading[]>([]);
  const [traffic, setTraffic] = useState<TrafficReading[]>([]);
  const [actions, setActions] = useState<SyncAction[]>([]);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

  const refresh = useCallback(async () => {
    try {
      const [h, t, b, c, tr, a] = await Promise.all([
        fetchHubState(),
        fetchTrains(),
        fetchBuses(),
        fetchCrowdReadings(),
        fetchTrafficReadings(),
        fetchPendingActions(),
      ]);
      setHubState(h);
      setTrains(t);
      setBuses(b);
      setCrowd(c);
      setTraffic(tr);
      setActions(a);
      setLastUpdate(new Date());
    } catch (err) {
      console.error('Refresh failed', err);
    }
  }, []);

  // Poll every 5s
  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 5000);
    return () => clearInterval(id);
  }, [refresh]);

  const tabStyle = (t: Tab): React.CSSProperties => ({
    padding: '8px 18px',
    borderRadius: '8px',
    border: 'none',
    backgroundColor: activeTab === t ? '#3b82f6' : 'transparent',
    color: activeTab === t ? '#fff' : '#94a3b8',
    cursor: 'pointer',
    fontSize: '13px',
    fontWeight: activeTab === t ? 'bold' : 'normal',
    transition: 'all 0.2s',
  });

  return (
    <div style={{ minHeight: '100vh', background: '#0f172a', color: '#e2e8f0' }}>
      {/* Header */}
      <header style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        padding: '12px 24px',
        background: '#1e293b',
        borderBottom: '1px solid #334155',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ fontSize: '24px' }}>🚇</span>
          <div>
            <h1 style={{ margin: 0, fontSize: '18px' }}>UTSP Operator Dashboard</h1>
            <span style={{ color: '#94a3b8', fontSize: '11px' }}>
              Last update: {lastUpdate.toLocaleTimeString()}
            </span>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <span style={{ color: '#94a3b8', fontSize: '13px' }}>
            {role ?? 'operator'}
          </span>
          <button
            onClick={logout}
            style={{
              padding: '6px 16px',
              borderRadius: '8px',
              border: '1px solid #334155',
              backgroundColor: 'transparent',
              color: '#94a3b8',
              cursor: 'pointer',
              fontSize: '13px',
            }}
          >
            Logout
          </button>
        </div>
      </header>

      {/* Tab Bar */}
      <nav style={{
        display: 'flex',
        gap: '4px',
        padding: '12px 24px',
        background: '#1e293b',
        borderBottom: '1px solid #334155',
        overflowX: 'auto',
      }}>
        {TABS.map((t) => (
          <button key={t} style={tabStyle(t)} onClick={() => setActiveTab(t)}>
            {t}
            {t === 'Actions' && actions.length > 0 && (
              <span style={{
                marginLeft: '6px',
                background: '#ef4444',
                color: '#fff',
                borderRadius: '10px',
                padding: '1px 7px',
                fontSize: '11px',
                fontWeight: 'bold',
              }}>
                {actions.length}
              </span>
            )}
          </button>
        ))}
      </nav>

      {/* Content */}
      <main style={{ padding: '20px 24px' }}>
        {activeTab === 'Overview' && (
          <div>
            <HubStatusPanel summary={hubState?.summary ?? null} />
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginTop: '20px' }}>
              <Section title="Upcoming Trains">
                <TrainList trains={trains.slice(0, 5)} />
              </Section>
              <Section title="Active Buses">
                <BusList buses={buses.slice(0, 5)} onRefresh={refresh} />
              </Section>
              <Section title="Crowd Zones">
                <CrowdMonitor readings={crowd} />
              </Section>
              <Section title="Pending Actions">
                <ActionQueue actions={actions.slice(0, 4)} onRefresh={refresh} />
              </Section>
            </div>
          </div>
        )}

        {activeTab === 'Trains' && (
          <Section title="All Trains">
            <TrainList trains={trains} />
          </Section>
        )}

        {activeTab === 'Buses' && (
          <Section title="All Buses">
            <BusList buses={buses} onRefresh={refresh} />
          </Section>
        )}

        {activeTab === 'Crowd' && (
          <Section title="Crowd Density by Zone">
            <CrowdMonitor readings={crowd} />
          </Section>
        )}

        {activeTab === 'Traffic' && (
          <Section title="Traffic Congestion">
            <TrafficView readings={traffic} />
          </Section>
        )}

        {activeTab === 'Actions' && (
          <Section title="Sync Actions Queue">
            <ActionQueue actions={actions} onRefresh={refresh} />
          </Section>
        )}
      </main>
    </div>
  );
};

/* ---- helper wrapper ---- */
const Section: React.FC<{ title: string; noPad?: boolean; children: React.ReactNode }> = ({
  title,
  noPad,
  children,
}) => (
  <div style={{
    background: '#1e293b',
    borderRadius: '12px',
    overflow: 'hidden',
  }}>
    <div style={{
      padding: '14px 20px',
      borderBottom: '1px solid #334155',
      fontWeight: 'bold',
      fontSize: '14px',
    }}>
      {title}
    </div>
    <div style={noPad ? {} : { padding: '12px' }}>
      {children}
    </div>
  </div>
);
