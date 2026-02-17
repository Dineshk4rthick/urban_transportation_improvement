/**
 * Custom hooks for WebSocket connection and data polling.
 */
import { useEffect, useRef, useCallback } from 'react';
import { useDashboardStore } from '../store';
import { getHubState, getPendingApprovals } from '../services/api';

/**
 * Hook to establish WebSocket connection to operator channel.
 */
export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const { token, setWsConnected, setHubState } = useDashboardStore();

  useEffect(() => {
    if (!token) return;

    const wsUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/operator?token=${token}`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log('[WS] Connected to operator channel');
      setWsConnected(true);
    };

    ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        if (message.type === 'hub_state' && message.data) {
          setHubState(message.data);
        }
      } catch (e) {
        console.error('[WS] Parse error:', e);
      }
    };

    ws.onclose = () => {
      console.log('[WS] Disconnected');
      setWsConnected(false);
      // Reconnect after 3 seconds
      setTimeout(() => {
        if (wsRef.current === ws) {
          wsRef.current = null;
        }
      }, 3000);
    };

    ws.onerror = (error) => {
      console.error('[WS] Error:', error);
    };

    return () => {
      ws.close();
    };
  }, [token]);

  return wsRef;
}

/**
 * Hook to poll hub state and actions at regular intervals.
 */
export function usePolling(intervalMs = 5000) {
  const { setHubState, setPendingActions, isAuthenticated } = useDashboardStore();

  const poll = useCallback(async () => {
    if (!isAuthenticated) return;
    try {
      const [state, actions] = await Promise.all([
        getHubState(),
        getPendingApprovals(),
      ]);
      setHubState(state);
      setPendingActions(actions);
    } catch (err) {
      console.error('Polling error:', err);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    poll();
    const interval = setInterval(poll, intervalMs);
    return () => clearInterval(interval);
  }, [poll, intervalMs]);
}
