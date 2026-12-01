import React from 'react';
import { csvDataUrl } from '../utils/csv';

// Date range filter + "Export CSV" link, shown above each records table
// Extra filters (like the activity type) can be passed as children
export default function TableTools({ dates, onDatesChange, columns, rows, fileName, children }) {
  const hasDates = dates.from || dates.to;
  return (
    <div className="table-tools">
      <div className="date-filter">
        {children}
        <label>
          From
          <input
            type="date"
            aria-label="From date"
            value={dates.from}
            max={dates.to || undefined}
            onChange={(e) => onDatesChange({ ...dates, from: e.target.value })}
          />
        </label>
        <label>
          To
          <input
            type="date"
            aria-label="To date"
            value={dates.to}
            min={dates.from || undefined}
            onChange={(e) => onDatesChange({ ...dates, to: e.target.value })}
          />
        </label>
        {hasDates && (
          <button type="button" className="clear-btn" onClick={() => onDatesChange({ from: '', to: '' })}>
            Clear dates
          </button>
        )}
      </div>
      <a
        className="export-btn"
        href={csvDataUrl(columns, rows)}
        download={`${fileName}.csv`}
        aria-disabled={rows.length === 0}
      >
        Export CSV
      </a>
    </div>
  );
}

// Turns { from, to } into query params for the API
export function dateParams(dates) {
  const params = {};
  if (dates.from) params.from = dates.from;
  if (dates.to) params.to = dates.to;
  return params;
}
