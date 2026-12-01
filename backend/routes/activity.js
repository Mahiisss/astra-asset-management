const router = require('express').Router();
const db = require('../db/database');
const { authenticate, baseFilter } = require('../middleware/auth');
const { dateRange } = require('../middleware/validate');

const TYPES = ['purchase', 'transfer', 'assignment', 'expenditure'];

// One timeline of every stock movement, newest first.
const ACTIVITY_SQL = `
  SELECT 'purchase' AS type, p.id, p.asset_name, p.quantity, p.base AS base, NULL AS to_base,
         'Purchased for ' || p.base AS details, u.name AS by_name, p.date
    FROM purchases p LEFT JOIN users u ON p.purchased_by = u.id
  UNION ALL
  SELECT 'transfer', t.id, t.asset_name, t.quantity, t.from_base, t.to_base,
         t.from_base || ' → ' || t.to_base, u.name, t.date
    FROM transfers t LEFT JOIN users u ON t.transferred_by = u.id
  UNION ALL
  SELECT 'assignment', a.id, a.asset_name, a.quantity, a.base, NULL,
         'Assigned to ' || a.assigned_to || CASE WHEN a.returned THEN ' (returned)' ELSE '' END, u.name, a.date
    FROM assignments a LEFT JOIN users u ON a.assigned_by = u.id
  UNION ALL
  SELECT 'expenditure', e.id, e.asset_name, e.quantity, e.base, NULL,
         e.reason, u.name, e.date
    FROM expenditures e LEFT JOIN users u ON e.expended_by = u.id
`;

// GET /api/activity?type=&from=&to=&limit=
router.get('/', authenticate, baseFilter, (req, res) => {
  const { type } = req.query;
  const conditions = [];
  const params = [];

  if (type) {
    if (!TYPES.includes(type)) {
      return res.status(400).json({ error: `type must be one of: ${TYPES.join(', ')}` });
    }
    conditions.push('type = ?');
    params.push(type);
  }

  // Non-admins see movements that touch their own base (including transfers into it)
  if (req.baseFilter) {
    conditions.push('(base = ? OR to_base = ?)');
    params.push(req.baseFilter, req.baseFilter);
  }

  const dateError = dateRange(req.query, 'date', conditions, params);
  if (dateError) return res.status(400).json({ error: dateError });

  const limit = Math.min(Math.max(parseInt(req.query.limit, 10) || 200, 1), 1000);
  const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : '';

  const rows = db
    .prepare(`SELECT * FROM (${ACTIVITY_SQL}) ${where} ORDER BY date DESC, id DESC LIMIT ?`)
    .all(...params, limit);

  res.json(rows);
});

module.exports = router;
