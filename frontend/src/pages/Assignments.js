import React, { useCallback, useEffect, useState } from 'react';
import api from '../api/axios';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import TableTools, { dateParams } from '../components/TableTools';
import BaseSelect from '../components/BaseSelect';
import { formatDate } from '../utils/format';
import './FormPage.css';

const emptyForm = (user) => ({ asset_name: '', base: user.base || '', assigned_to: '', quantity: '', notes: '' });

const CSV_COLUMNS = [
  { label: 'Asset', value: (a) => a.asset_name },
  { label: 'Base', value: (a) => a.base },
  { label: 'Assigned To', value: (a) => a.assigned_to },
  { label: 'Quantity', value: (a) => a.quantity },
  { label: 'Status', value: (a) => (a.returned ? 'Returned' : 'Active') },
  { label: 'Assigned By', value: (a) => a.assigned_by_name },
  { label: 'Date', value: (a) => a.date },
];

export default function Assignments() {
  const { can, user } = useAuth();
  const showToast = useToast();
  const [assignments, setAssignments] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(emptyForm(user));
  const [error, setError] = useState('');
  const [tableError, setTableError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [dates, setDates] = useState({ from: '', to: '' });

  const fetchAssignments = useCallback(async () => {
    const { data } = await api.get('/assignments', { params: dateParams(dates) });
    setAssignments(data);
  }, [dates]);

  useEffect(() => { fetchAssignments(); }, [fetchAssignments]);

  const handleReturn = async (a) => {
    setTableError('');
    try {
      await api.patch(`/assignments/${a.id}/return`);
      showToast(`${a.quantity} × ${a.asset_name} returned to stock`);
      fetchAssignments();
    } catch (err) {
      setTableError(err.response?.data?.error || 'Return failed');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await api.post('/assignments', { ...form, quantity: Number(form.quantity) });
      showToast(`Assigned ${form.quantity} × ${form.asset_name} to ${form.assigned_to}`);
      setShowForm(false);
      setForm(emptyForm(user));
      fetchAssignments();
    } catch (err) {
      setError(err.response?.data?.error || 'Assignment failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="form-page">
      <div className="page-header-row">
        <div>
          <h2>Assignments</h2>
          <p>Assign assets to personnel</p>
        </div>
        {can('admin', 'base_commander') && (
          <button className="primary-btn" onClick={() => setShowForm(!showForm)}>
            {showForm ? 'Cancel' : '+ New Assignment'}
          </button>
        )}
      </div>

      {showForm && (
        <div className="form-card">
          <h3>Assign Asset</h3>
          {error && <div className="error-banner">{error}</div>}
          <form onSubmit={handleSubmit} className="grid-form">
            <div>
              <label>Asset Name</label>
              <input value={form.asset_name} onChange={e => setForm({...form, asset_name: e.target.value})} maxLength={100} required />
            </div>
            <div>
              <label>Base</label>
              <BaseSelect value={form.base} onChange={base => setForm({...form, base})} disabled={user.role !== 'admin'} />
            </div>
            <div>
              <label>Assigned To</label>
              <input value={form.assigned_to} onChange={e => setForm({...form, assigned_to: e.target.value})} placeholder="Sgt. John Doe" maxLength={100} required />
            </div>
            <div>
              <label>Quantity</label>
              <input type="number" min="1" step="1" value={form.quantity} onChange={e => setForm({...form, quantity: e.target.value})} required />
            </div>
            <div className="full-width">
              <button type="submit" className="primary-btn" disabled={submitting}>
                {submitting ? 'Saving...' : 'Assign'}
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="section-card">
        {tableError && <div className="error-banner">{tableError}</div>}
        <TableTools dates={dates} onDatesChange={setDates} columns={CSV_COLUMNS} rows={assignments} fileName="assignments" />
        <table className="data-table">
          <thead>
            <tr><th>Asset</th><th>Base</th><th>Assigned To</th><th>Qty</th><th>Status</th><th>Date</th><th></th></tr>
          </thead>
          <tbody>
            {assignments.map(a => (
              <tr key={a.id}>
                <td>{a.asset_name}</td>
                <td>{a.base}</td>
                <td>{a.assigned_to}</td>
                <td>{a.quantity}</td>
                <td><span className={`badge ${a.returned ? 'badge-returned' : 'badge-active'}`}>{a.returned ? 'Returned' : 'Active'}</span></td>
                <td>{formatDate(a.date)}</td>
                <td>
                  {!a.returned && can('admin', 'base_commander') && (
                    <button className="small-btn" onClick={() => handleReturn(a)}>Return</button>
                  )}
                </td>
              </tr>
            ))}
            {assignments.length === 0 && <tr><td colSpan="7" className="empty">No assignments</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
