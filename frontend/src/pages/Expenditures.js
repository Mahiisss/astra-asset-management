import React, { useCallback, useEffect, useState } from 'react';
import api from '../api/axios';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import TableTools, { dateParams } from '../components/TableTools';
import BaseSelect from '../components/BaseSelect';
import { formatDate } from '../utils/format';
import './FormPage.css';

const emptyForm = (user) => ({ asset_name: '', base: user.base || '', quantity: '', reason: '', notes: '' });

const CSV_COLUMNS = [
  { label: 'Asset', value: (e) => e.asset_name },
  { label: 'Base', value: (e) => e.base },
  { label: 'Quantity', value: (e) => e.quantity },
  { label: 'Reason', value: (e) => e.reason },
  { label: 'Logged By', value: (e) => e.expended_by_name },
  { label: 'Date', value: (e) => e.date },
  { label: 'Notes', value: (e) => e.notes },
];

export default function Expenditures() {
  const { can, user } = useAuth();
  const showToast = useToast();
  const [expenditures, setExpenditures] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(emptyForm(user));
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [dates, setDates] = useState({ from: '', to: '' });

  const fetchExpenditures = useCallback(async () => {
    const { data } = await api.get('/expenditures', { params: dateParams(dates) });
    setExpenditures(data);
  }, [dates]);

  useEffect(() => { fetchExpenditures(); }, [fetchExpenditures]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await api.post('/expenditures', { ...form, quantity: Number(form.quantity) });
      showToast(`Expenditure logged: ${form.quantity} × ${form.asset_name}`);
      setShowForm(false);
      setForm(emptyForm(user));
      fetchExpenditures();
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to record expenditure');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="form-page">
      <div className="page-header-row">
        <div>
          <h2>Expenditures</h2>
          <p>Log consumed or expended assets</p>
        </div>
        {can('admin', 'base_commander', 'logistics_officer') && (
          <button className="primary-btn" onClick={() => setShowForm(!showForm)}>
            {showForm ? 'Cancel' : '+ Log Expenditure'}
          </button>
        )}
      </div>

      {showForm && (
        <div className="form-card">
          <h3>Record Expenditure</h3>
          {error && <div className="error-banner">{error}</div>}
          <form onSubmit={handleSubmit} className="grid-form">
            <div>
              <label>Asset Name</label>
              <input value={form.asset_name} onChange={e => setForm({ ...form, asset_name: e.target.value })} maxLength={100} required />
            </div>
            <div>
              <label>Base</label>
              <BaseSelect value={form.base} onChange={base => setForm({ ...form, base })} disabled={user.role !== 'admin'} />
            </div>
            <div>
              <label>Quantity</label>
              <input type="number" min="1" step="1" value={form.quantity} onChange={e => setForm({ ...form, quantity: e.target.value })} required />
            </div>
            <div>
              <label>Reason</label>
              <select value={form.reason} onChange={e => setForm({ ...form, reason: e.target.value })} required>
                <option value="">Select reason</option>
                <option value="Training exercise">Training exercise</option>
                <option value="Combat operation">Combat operation</option>
                <option value="Damaged / destroyed">Damaged / destroyed</option>
                <option value="Routine consumption">Routine consumption</option>
                <option value="Other">Other</option>
              </select>
            </div>
            <div className="full-width">
              <label>Notes (optional)</label>
              <input value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} maxLength={500} />
            </div>
            <div className="full-width">
              <button type="submit" className="primary-btn" disabled={submitting}>
                {submitting ? 'Saving...' : 'Log Expenditure'}
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="section-card">
        <TableTools dates={dates} onDatesChange={setDates} columns={CSV_COLUMNS} rows={expenditures} fileName="expenditures" />
        <table className="data-table">
          <thead>
            <tr><th>Asset</th><th>Base</th><th>Qty</th><th>Reason</th><th>Logged By</th><th>Date</th></tr>
          </thead>
          <tbody>
            {expenditures.map(e => (
              <tr key={e.id}>
                <td>{e.asset_name}</td>
                <td>{e.base}</td>
                <td>{e.quantity}</td>
                <td>{e.reason}</td>
                <td>{e.expended_by_name || '—'}</td>
                <td>{formatDate(e.date)}</td>
              </tr>
            ))}
            {expenditures.length === 0 && (
              <tr><td colSpan="6" className="empty">No expenditures recorded</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
