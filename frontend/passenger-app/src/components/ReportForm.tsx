/**
 * Crowd report form – passengers can report conditions.
 */
import React, { useState } from 'react';
import { submitCrowdReport } from '../services/api';

const ZONES = [
  'platform_1', 'platform_2', 'main_concourse',
  'bus_bay_north', 'bus_bay_south', 'subway_entrance',
];

const CATEGORIES = [
  { value: 'overcrowding', label: 'Overcrowding' },
  { value: 'delay_report', label: 'Delay Report' },
  { value: 'safety_concern', label: 'Safety Concern' },
  { value: 'facility_issue', label: 'Facility Issue' },
  { value: 'general', label: 'General' },
];

export const ReportForm: React.FC = () => {
  const [zone, setZone] = useState(ZONES[0]);
  const [category, setCategory] = useState('overcrowding');
  const [severity, setSeverity] = useState(3);
  const [description, setDescription] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess(false);
    try {
      await submitCrowdReport({ zone_id: zone, category, severity, description: description || undefined });
      setSuccess(true);
      setDescription('');
      setSeverity(3);
      setTimeout(() => setSuccess(false), 3000);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to submit report');
    } finally {
      setSubmitting(false);
    }
  };

  const selectStyle: React.CSSProperties = {
    width: '100%',
    padding: '10px 14px',
    borderRadius: '8px',
    border: '1px solid #334155',
    backgroundColor: '#0f172a',
    color: '#e2e8f0',
    fontSize: '14px',
    appearance: 'none',
    outline: 'none',
  };

  return (
    <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {success && (
        <div style={{ background: '#22c55e20', border: '1px solid #22c55e', borderRadius: '8px', padding: '10px', color: '#22c55e', fontSize: '13px' }}>
          Report submitted — thank you!
        </div>
      )}
      {error && (
        <div style={{ background: '#ef444420', border: '1px solid #ef4444', borderRadius: '8px', padding: '10px', color: '#ef4444', fontSize: '13px' }}>
          {error}
        </div>
      )}

      <div>
        <label style={{ color: '#94a3b8', fontSize: '12px', display: 'block', marginBottom: '4px' }}>Zone</label>
        <select value={zone} onChange={(e) => setZone(e.target.value)} style={selectStyle}>
          {ZONES.map((z) => <option key={z} value={z}>{z.replace(/_/g, ' ')}</option>)}
        </select>
      </div>

      <div>
        <label style={{ color: '#94a3b8', fontSize: '12px', display: 'block', marginBottom: '4px' }}>Category</label>
        <select value={category} onChange={(e) => setCategory(e.target.value)} style={selectStyle}>
          {CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
        </select>
      </div>

      <div>
        <label style={{ color: '#94a3b8', fontSize: '12px', display: 'block', marginBottom: '6px' }}>
          Severity: {severity}/5
        </label>
        <div style={{ display: 'flex', gap: '8px' }}>
          {[1, 2, 3, 4, 5].map((v) => (
            <button
              type="button"
              key={v}
              onClick={() => setSeverity(v)}
              style={{
                flex: 1,
                padding: '8px',
                borderRadius: '8px',
                border: severity === v ? '2px solid #3b82f6' : '1px solid #334155',
                backgroundColor: severity === v ? '#3b82f620' : '#0f172a',
                color: severity === v ? '#3b82f6' : '#94a3b8',
                cursor: 'pointer',
                fontWeight: 'bold',
                fontSize: '14px',
              }}
            >
              {v}
            </button>
          ))}
        </div>
      </div>

      <div>
        <label style={{ color: '#94a3b8', fontSize: '12px', display: 'block', marginBottom: '4px' }}>Details (optional)</label>
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={3}
          maxLength={500}
          style={{
            ...selectStyle,
            resize: 'vertical',
          }}
        />
      </div>

      <button
        type="submit"
        disabled={submitting}
        style={{
          padding: '12px',
          borderRadius: '8px',
          border: 'none',
          backgroundColor: submitting ? '#334155' : '#3b82f6',
          color: '#fff',
          fontWeight: 'bold',
          fontSize: '15px',
          cursor: submitting ? 'not-allowed' : 'pointer',
        }}
      >
        {submitting ? 'Submitting…' : 'Submit Report'}
      </button>
    </form>
  );
};
