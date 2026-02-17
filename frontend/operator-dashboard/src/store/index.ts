/**
 * Zustand store for operator dashboard state management.
 */
import { create } from 'zustand';
import type { HubState, SyncAction } from '../types';

interface DashboardStore {
  // Auth
  isAuthenticated: boolean;
  token: string | null;
  role: string | null;
  setAuth: (token: string, role: string) => void;
  logout: () => void;

  // Hub state
  hubState: HubState | null;
  setHubState: (state: HubState) => void;

  // Pending actions
  pendingActions: SyncAction[];
  setPendingActions: (actions: SyncAction[]) => void;

  // WebSocket
  wsConnected: boolean;
  setWsConnected: (connected: boolean) => void;

  // UI state
  selectedTab: string;
  setSelectedTab: (tab: string) => void;
}

export const useDashboardStore = create<DashboardStore>((set) => ({
  // Auth
  isAuthenticated: !!localStorage.getItem('utsp_token'),
  token: localStorage.getItem('utsp_token'),
  role: localStorage.getItem('utsp_role'),
  setAuth: (token, role) => {
    localStorage.setItem('utsp_token', token);
    localStorage.setItem('utsp_role', role);
    set({ isAuthenticated: true, token, role });
  },
  logout: () => {
    localStorage.removeItem('utsp_token');
    localStorage.removeItem('utsp_role');
    set({ isAuthenticated: false, token: null, role: null });
  },

  // Hub state
  hubState: null,
  setHubState: (state) => set({ hubState: state }),

  // Pending actions
  pendingActions: [],
  setPendingActions: (actions) => set({ pendingActions: actions }),

  // WebSocket
  wsConnected: false,
  setWsConnected: (connected) => set({ wsConnected: connected }),

  // UI state
  selectedTab: 'overview',
  setSelectedTab: (tab) => set({ selectedTab: tab }),
}));

// Alias for convenience
export const useStore = useDashboardStore;
