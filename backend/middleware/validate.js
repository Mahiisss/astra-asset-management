// Request body validation. Each route lists its fields; anything invalid is
// rejected with 400 before it can reach the database.

const { BASES } = require('../config');

const ASSET_TYPES = ['vehicle', 'weapon', 'ammunition', 'equipment'];
const UNITS = ['units', 'rounds', 'kg'];
const MAX_QUANTITY = 1_000_000_000;

const rules = {
  text: (max = 100) => (value, name) => {
    if (typeof value !== 'string' || !value.trim()) return `${name} is required`;
    if (value.trim().length > max) return `${name} must be at most ${max} characters`;
    return null;
  },
  optionalText: (max = 500) => (value, name) => {
    if (value === undefined || value === null || value === '') return null;
    if (typeof value !== 'string') return `${name} must be text`;
    if (value.length > max) return `${name} must be at most ${max} characters`;
    return null;
  },
  quantity: () => (value, name) => {
    if (!Number.isInteger(value) || value <= 0 || value > MAX_QUANTITY) {
      return `${name} must be a whole number greater than 0`;
    }
    return null;
  },
  // Must be one of the configured bases, so a typo can't create a new base
  base: () => (value, name) => {
    if (typeof value !== 'string' || !value.trim()) return `${name} is required`;
    if (!BASES.includes(value.trim())) return `${name} must be one of: ${BASES.join(', ')}`;
    return null;
  },
  oneOf: (allowed, { optional = false } = {}) => (value, name) => {
    if (optional && (value === undefined || value === null || value === '')) return null;
    if (!allowed.includes(value)) return `${name} must be one of: ${allowed.join(', ')}`;
    return null;
  },
};

// validateBody({ asset_name: rules.text(), quantity: rules.quantity() })
function validateBody(schema) {
  return (req, res, next) => {
    const body = req.body && typeof req.body === 'object' ? req.body : {};
    for (const [field, check] of Object.entries(schema)) {
      const error = check(body[field], field);
      if (error) return res.status(400).json({ error });
    }
    // Trim text fields so " Alpha Base " and "Alpha Base" are the same base
    for (const field of Object.keys(schema)) {
      if (typeof body[field] === 'string') body[field] = body[field].trim();
    }
    req.body = body;
    next();
  };
}

// Optional ?from=YYYY-MM-DD&to=YYYY-MM-DD filters, used by the list endpoints.
// Adds SQL conditions on the given date column; returns an error message or null.
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
function dateRange(query, column, conditions, params) {
  const { from, to } = query;
  if (from) {
    if (!DATE_RE.test(from)) return 'from must be a date like 2026-01-31';
    conditions.push(`${column} >= ?`);
    params.push(from);
  }
  if (to) {
    if (!DATE_RE.test(to)) return 'to must be a date like 2026-01-31';
    conditions.push(`${column} < date(?, '+1 day')`);
    params.push(to);
  }
  return null;
}

module.exports = { rules, validateBody, dateRange, ASSET_TYPES, UNITS };
