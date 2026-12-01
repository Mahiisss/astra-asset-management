import React, { useCallback, useEffect, useState } from 'react';
import api from '../api/axios';
import TableTools, { dateParams } from '../components/TableTools';
import { formatDateTime } from '../utils/format';
import './FormPage.css';

const TYPES = [
  { value: '', label: 'All activity' },
  { value: 'purchase', label: 'Purchases' },
  { value: 'transfer', label: 'Transfers' },
  { value: 'assignment', label: 'Assignments' },
  { value: 'expenditure', label: 'Expenditures' },
];

const CSV_COLUMNS = [
  { label: 'Date', value: (a) => a.date },
  { label: 'Type', value: (a) => a.type },
  { label: 'Asset', value: (a) => a.asset_name },
  { label: 'Quantity', value: (a) => a.quantity },
  { label: 'Details', value: (a) => a.details },
  { label: 'By', value: (a) => a.by_name },
];

// One timeline of every stock movement: an audit log
export default function Activity() {
  const [rows, setRows] = useState([]);
  const [type, setType] = useState('');
  const [dates, setDates] = useState({ from: '', to: '' });
  const [loading, setLoading] = useState(true);

  const fetchActivity = useCallback(async () => {
    setLoading(true);
    const params = dateParams(dates);
    if (type) params.type = type;
    const { data } = await api.get('/activity', { params });
    setRows(data);
    setLoading(false);
  }, [dates, type]);

  useEffect(() => { fetchActivity(); }, [fetchActivity]);

  return (
    <div className="form-page">
      <div className="page-header-row">
        <div>
          <h2>Activity Log</h2>
          <p>Every purchase, transfer, assignment and expenditure, newest first</p>
        </div>
      </div>

      <div className="section-card">
        <TableTools dates={dates} onDatesChange={setDates} columns={CSV_COLUMNS} rows={rows} fileName="activity-log">
          <label>
            Type
            <select aria-label="Activity type" className="type-select" value={type} onChange={(e) => setType(e.target.value)}>
              {TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
            </select>
          </label>
        </TableTools>
        <table className="data-table">
          <thead>
            <tr><th>When</th><th>Type</th><th>Asset</th><th>Qty</th><th>Details</th><th>By</th></tr>
          </thead>
          <tbody>
            {!loading && rows.map((a) => (
              <tr key={`${a.type}-${a.id}`}>
                <td>{formatDateTime(a.date)}</td>
                <td><span className={`badge badge-activity-${a.type}`}>{a.type}</span></td>
                <td>{a.asset_name}</td>
                <td>{a.quantity}</td>
                <td>{a.details}</td>
                <td>{a.by_name || '—'}</td>
              </tr>
            ))}
            {!loading && rows.length === 0 && <tr><td colSpan="6" className="empty">No activity found</td></tr>}
            {loading && <tr><td colSpan="6" className="empty">Loading...</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
