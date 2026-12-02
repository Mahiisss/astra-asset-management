import React, { useCallback, useEffect, useState } from 'react';
import api from '../api/axios';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import TableTools, { dateParams } from '../components/TableTools';
import BaseSelect from '../components/BaseSelect';
import { formatDate } from '../utils/format';
import './FormPage.css';

const emptyForm = (user) => ({ asset_name: '', asset_type: 'vehicle', base: user.base || '', quantity: '', unit: 'units', notes: '' });

const CSV_COLUMNS = [
  { label: 'Asset', value: (p) => p.asset_name },
  { label: 'Type', value: (p) => p.asset_type },
  { label: 'Base', value: (p) => p.base },
  { label: 'Quantity', value: (p) => p.quantity },
  { label: 'Unit', value: (p) => p.unit },
  { label: 'Purchased By', value: (p) => p.buyer_name },
  { label: 'Date', value: (p) => p.date },
  { label: 'Notes', value: (p) => p.notes },
];

export default function Purchases() {
  const { can, user } = useAuth();
  const showToast = useToast();
  const [purchases, setPurchases] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(emptyForm(user));
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [dates, setDates] = useState({ from: '', to: '' });

  const fetchPurchases = useCallback(async () => {
    const { data } = await api.get('/purchases', { params: dateParams(dates) });
    setPurchases(data);
  }, [dates]);

  useEffect(() => { fetchPurchases(); }, [fetchPurchases]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await api.post('/purchases', { ...form, quantity: Number(form.quantity) });
      showToast(`Purchase recorded: ${form.quantity} × ${form.asset_name}`);
      setShowForm(false);
      setForm(emptyForm(user));
      fetchPurchases();
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to record purchase');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="form-page">
      <div className="page-header-row">
        <div>
          <h2>Purchases</h2>
          <p>Record new asset acquisitions</p>
        </div>
        {can('admin', 'base_commander') && (
          <button className="primary-btn" onClick={() => setShowForm(!showForm)}>
            {showForm ? 'Cancel' : '+ New Purchase'}
          </button>
        )}
      </div>

      {showForm && (
        <div className="form-card">
          <h3>Record Purchase</h3>
          {error && <div className="error-banner">{error}</div>}
          <form onSubmit={handleSubmit} className="grid-form">
            <div>
              <label>Asset Name</label>
              <input value={form.asset_name} onChange={e => setForm({...form, asset_name: e.target.value})} maxLength={100} required />
            </div>
            <div>
              <label>Type</label>
              <select value={form.asset_type} onChange={e => setForm({...form, asset_type: e.target.value})}>
                <option value="vehicle">Vehicle</option>
                <option value="weapon">Weapon</option>
                <option value="ammunition">Ammunition</option>
                <option value="equipment">Equipment</option>
              </select>
            </div>
            <div>
              <label>Base</label>
              <BaseSelect value={form.base} onChange={base => setForm({...form, base})} disabled={user.role !== 'admin'} />
            </div>
            <div>
              <label>Quantity</label>
              <input type="number" min="1" step="1" value={form.quantity} onChange={e => setForm({...form, quantity: e.target.value})} required />
            </div>
            <div>
              <label>Unit</label>
              <select value={form.unit} onChange={e => setForm({...form, unit: e.target.value})}>
                <option value="units">Units</option>
                <option value="rounds">Rounds</option>
                <option value="kg">Kg</option>
              </select>
            </div>
            <div className="full-width">
              <label>Notes (optional)</label>
              <input value={form.notes} onChange={e => setForm({...form, notes: e.target.value})} maxLength={500} />
            </div>
            <div className="full-width">
              <button type="submit" className="primary-btn" disabled={submitting}>
                {submitting ? 'Saving...' : 'Submit Purchase'}
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="section-card">
        <TableTools dates={dates} onDatesChange={setDates} columns={CSV_COLUMNS} rows={purchases} fileName="purchases" />
        <table className="data-table">
          <thead>
            <tr>
              <th>Asset</th><th>Type</th><th>Base</th><th>Qty</th><th>Purchased By</th><th>Date</th>
            </tr>
          </thead>
          <tbody>
            {purchases.map(p => (
              <tr key={p.id}>
                <td>{p.asset_name}</td>
                <td><span className={`badge badge-${p.asset_type}`}>{p.asset_type}</span></td>
                <td>{p.base}</td>
                <td>{p.quantity} {p.unit}</td>
                <td>{p.buyer_name || '—'}</td>
                <td>{formatDate(p.date)}</td>
              </tr>
            ))}
            {purchases.length === 0 && <tr><td colSpan="6" className="empty">No purchases recorded</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
