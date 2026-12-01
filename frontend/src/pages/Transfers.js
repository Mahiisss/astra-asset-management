import React, { useCallback, useEffect, useState } from 'react';
import api from '../api/axios';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import TableTools, { dateParams } from '../components/TableTools';
import { formatDate } from '../utils/format';
import './FormPage.css';

const emptyForm = (user) => ({ asset_name: '', asset_type: 'vehicle', from_base: user.base || '', to_base: '', quantity: '', notes: '' });

const CSV_COLUMNS = [
  { label: 'Asset', value: (t) => t.asset_name },
  { label: 'From', value: (t) => t.from_base },
  { label: 'To', value: (t) => t.to_base },
  { label: 'Quantity', value: (t) => t.quantity },
  { label: 'By', value: (t) => t.transferred_by_name },
  { label: 'Date', value: (t) => t.date },
  { label: 'Notes', value: (t) => t.notes },
];

export default function Transfers() {
  const { can, user } = useAuth();
  const showToast = useToast();
  const [transfers, setTransfers] = useState([]);
  const [assets, setAssets] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(emptyForm(user));
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [dates, setDates] = useState({ from: '', to: '' });

  const fetchTransfers = useCallback(async () => {
    const { data } = await api.get('/transfers', { params: dateParams(dates) });
    setTransfers(data);
  }, [dates]);

  useEffect(() => { fetchTransfers(); }, [fetchTransfers]);
  useEffect(() => { api.get('/assets').then(r => setAssets(r.data)); }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await api.post('/transfers', { ...form, quantity: Number(form.quantity) });
      showToast(`Transferred ${form.quantity} × ${form.asset_name} to ${form.to_base}`);
      setShowForm(false);
      setForm(emptyForm(user));
      fetchTransfers();
    } catch (err) {
      setError(err.response?.data?.error || 'Transfer failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="form-page">
      <div className="page-header-row">
        <div>
          <h2>Transfers</h2>
          <p>Move assets between bases</p>
        </div>
        {can('admin', 'base_commander') && (
          <button className="primary-btn" onClick={() => setShowForm(!showForm)}>
            {showForm ? 'Cancel' : '+ New Transfer'}
          </button>
        )}
      </div>

      {showForm && (
        <div className="form-card">
          <h3>Transfer Asset</h3>
          {error && <div className="error-banner">{error}</div>}
          <form onSubmit={handleSubmit} className="grid-form">
            <div>
              <label>Asset Name</label>
              <input
                list="asset-list"
                value={form.asset_name}
                maxLength={100}
                onChange={e => {
                  const a = assets.find(x => x.name === e.target.value);
                  setForm({...form, asset_name: e.target.value, asset_type: a?.type || form.asset_type});
                }}
                required
              />
              <datalist id="asset-list">
                {[...new Set(assets.map(a => a.name))].map(n => <option key={n} value={n} />)}
              </datalist>
            </div>
            <div>
              <label>From Base</label>
              <input value={form.from_base} onChange={e => setForm({...form, from_base: e.target.value})} maxLength={100} required disabled={user.role !== 'admin'} />
            </div>
            <div>
              <label>To Base</label>
              <input value={form.to_base} onChange={e => setForm({...form, to_base: e.target.value})} maxLength={100} required />
            </div>
            <div>
              <label>Quantity</label>
              <input type="number" min="1" step="1" value={form.quantity} onChange={e => setForm({...form, quantity: e.target.value})} required />
            </div>
            <div className="full-width">
              <label>Notes</label>
              <input value={form.notes} onChange={e => setForm({...form, notes: e.target.value})} maxLength={500} />
            </div>
            <div className="full-width">
              <button type="submit" className="primary-btn" disabled={submitting}>
                {submitting ? 'Saving...' : 'Execute Transfer'}
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="section-card">
        <TableTools dates={dates} onDatesChange={setDates} columns={CSV_COLUMNS} rows={transfers} fileName="transfers" />
        <table className="data-table">
          <thead>
            <tr><th>Asset</th><th>From</th><th>To</th><th>Qty</th><th>By</th><th>Date</th></tr>
          </thead>
          <tbody>
            {transfers.map(t => (
              <tr key={t.id}>
                <td>{t.asset_name}</td>
                <td>{t.from_base}</td>
                <td>{t.to_base}</td>
                <td>{t.quantity}</td>
                <td>{t.transferred_by_name || '—'}</td>
                <td>{formatDate(t.date)}</td>
              </tr>
            ))}
            {transfers.length === 0 && <tr><td colSpan="6" className="empty">No transfers recorded</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
