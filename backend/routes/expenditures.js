const router = require('express').Router();
const db = require('../db/database');
const { authenticate, authorize, baseFilter } = require('../middleware/auth');
const { rules, validateBody, dateRange } = require('../middleware/validate');

// GET /api/expenditures?from=&to=
router.get('/', authenticate, baseFilter, (req, res) => {
  const conditions = [];
  const params = [];

  if (req.baseFilter) {
    conditions.push('e.base = ?');
    params.push(req.baseFilter);
  }

  const dateError = dateRange(req.query, 'e.date', conditions, params);
  if (dateError) return res.status(400).json({ error: dateError });

  const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : '';
  const data = db
    .prepare(`SELECT e.*, u.name as expended_by_name FROM expenditures e LEFT JOIN users u ON e.expended_by = u.id ${where} ORDER BY e.date DESC, e.id DESC`)
    .all(...params);

  res.json(data);
});

router.post(
  '/',
  authenticate,
  authorize('admin', 'base_commander', 'logistics_officer'),
  validateBody({
    asset_name: rules.text(),
    base: rules.text(),
    quantity: rules.quantity(),
    reason: rules.text(200),
    notes: rules.optionalText(),
  }),
  (req, res) => {
    const { asset_name, base, quantity, reason, notes } = req.body;

    // Only admins can log expenditures for other bases
    if (req.user.role !== 'admin' && req.user.base !== base) {
      return res.status(403).json({ error: 'You can only log expenditures for your own base' });
    }

    const doExpend = db.transaction(() => {
      const asset = db.prepare('SELECT * FROM assets WHERE name = ? AND base = ?').get(asset_name, base);
      if (!asset || asset.quantity < quantity) {
        return { error: `Insufficient stock. Available: ${asset?.quantity ?? 0}` };
      }

      db.prepare('UPDATE assets SET quantity = quantity - ? WHERE id = ?').run(quantity, asset.id);

      const result = db
        .prepare('INSERT INTO expenditures (asset_id, asset_name, base, quantity, reason, expended_by, notes) VALUES (?, ?, ?, ?, ?, ?, ?)')
        .run(asset.id, asset_name, base, quantity, reason, req.user.id, notes || null);
      return { id: result.lastInsertRowid };
    });

    const outcome = doExpend();
    if (outcome.error) return res.status(400).json({ error: outcome.error });
    res.status(201).json({ id: outcome.id });
  },
);

module.exports = router;
