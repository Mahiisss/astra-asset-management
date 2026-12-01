// Build a CSV file as a data: URL, so a plain <a download> link can save it.
// columns: [{ label: 'Asset', value: (row) => row.asset_name }, ...]
function escapeCell(value) {
  const text = value === null || value === undefined ? '' : String(value);
  // Stop spreadsheet apps from running cell text as a formula
  const safe = /^[=+\-@]/.test(text) ? `'${text}` : text;
  return /[",\n]/.test(safe) ? `"${safe.replace(/"/g, '""')}"` : safe;
}

export function toCsv(columns, rows) {
  const header = columns.map((c) => escapeCell(c.label)).join(',');
  const lines = rows.map((row) => columns.map((c) => escapeCell(c.value(row))).join(','));
  return [header, ...lines].join('\n');
}

export function csvDataUrl(columns, rows) {
  return 'data:text/csv;charset=utf-8,' + encodeURIComponent('﻿' + toCsv(columns, rows));
}
