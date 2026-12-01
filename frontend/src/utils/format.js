// The database stores dates in UTC as "YYYY-MM-DD HH:MM:SS"
export function parseDate(value) {
  if (!value) return null;
  return new Date(value.replace(' ', 'T') + (value.endsWith('Z') ? '' : 'Z'));
}

export function formatDate(value) {
  const d = parseDate(value);
  return d ? d.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : '—';
}

export function formatDateTime(value) {
  const d = parseDate(value);
  return d
    ? d.toLocaleString(undefined, { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
    : '—';
}

// Below these amounts an asset is flagged as low stock
export const LOW_STOCK_LIMITS = { units: 20, rounds: 5000, kg: 50 };

export function isLowStock(asset) {
  const limit = LOW_STOCK_LIMITS[asset.unit] ?? LOW_STOCK_LIMITS.units;
  return asset.quantity < limit;
}
