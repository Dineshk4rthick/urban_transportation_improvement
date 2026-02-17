/**
 * Action queue: pending operator approvals and action history.
 */
import React from 'react';
import type { SyncAction } from '../types';
import { approveAction } from '../services/api';

interface Props {
  actions: SyncAction[];
  onRefresh: () => void;
}

const impactColors: Record<string, string> = {
  critical: '#ef4444',
  high: '#f59e0b',
  medium: '#3b82f6',
  low: '#22c55e',
};

const statusColors: Record<string, string> = {
  proposed: '#f59e0b',
  approved: '#22c55e',
  executed: '#3b82f6',
  rejected: '#ef4444',
  expired: '#94a3b8',
};

export const ActionQueue: React.FC<Props> = ({ actions, onRefresh }) => {
  const handleApprove = async (actionId: string, approved: boolean) => {
    try {
      await approveAction(actionId, approved, approved ? 'Operator approved' : 'Operator rejected');
      onRefresh();
    } catch (err: any) {
      alert('Failed: ' + (err.response?.data?.detail || err.message));
    }
  };

  if (!actions.length) {
    return (
      <div style={{ color: '#94a3b8', padding: '20px', textAlign: 'center' }}>
        No pending actions
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', padding: '8px' }}>
      {actions.map((action) => (
        <div
          key={action.id}
          style={{
            background: '#1e293b',
            borderRadius: '12px',
            padding: '16px',
            borderLeft: `4px solid ${impactColors[action.impact]}`,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <div>
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center', marginBottom: '4px' }}>
                <span style={{
                  padding: '2px 8px',
                  borderRadius: '12px',
                  backgroundColor: impactColors[action.impact] + '20',
                  color: impactColors[action.impact],
                  fontSize: '11px',
                  fontWeight: 'bold',
                  textTransform: 'uppercase',
                }}>
                  {action.impact}
                </span>
                <span style={{
                  padding: '2px 8px',
                  borderRadius: '12px',
                  backgroundColor: statusColors[action.status] + '20',
                  color: statusColors[action.status],
                  fontSize: '11px',
                  fontWeight: 'bold',
                  textTransform: 'uppercase',
                }}>
                  {action.status}
                </span>
                <span style={{ color: '#94a3b8', fontSize: '12px' }}>
                  {action.action_type.replace(/_/g, ' ')}
                </span>
              </div>
              <div style={{ color: '#e2e8f0', fontSize: '14px', lineHeight: 1.5 }}>
                {action.reason}
              </div>
              {action.rule_id && (
                <div style={{ color: '#64748b', fontSize: '11px', marginTop: '4px' }}>
                  Rule: {action.rule_id} | Confidence: {((action.confidence || 0) * 100).toFixed(0)}%
                </div>
              )}
              <div style={{ color: '#64748b', fontSize: '11px' }}>
                {new Date(action.created_at).toLocaleString()}
              </div>
            </div>
            {action.status === 'proposed' && (
              <div style={{ display: 'flex', gap: '8px', flexShrink: 0, marginLeft: '16px' }}>
                <button
                  onClick={() => handleApprove(action.id, true)}
                  style={{
                    padding: '8px 16px',
                    borderRadius: '8px',
                    border: 'none',
                    backgroundColor: '#22c55e',
                    color: 'white',
                    cursor: 'pointer',
                    fontWeight: 'bold',
                    fontSize: '13px',
                  }}
                >
                  Approve
                </button>
                <button
                  onClick={() => handleApprove(action.id, false)}
                  style={{
                    padding: '8px 16px',
                    borderRadius: '8px',
                    border: '1px solid #ef4444',
                    backgroundColor: 'transparent',
                    color: '#ef4444',
                    cursor: 'pointer',
                    fontWeight: 'bold',
                    fontSize: '13px',
                  }}
                >
                  Reject
                </button>
              </div>
            )}
          </div>
        </div>
      ))}
    </div>
  );
};
