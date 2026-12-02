const router = require('express').Router();
const db = require('../db/database');
const { authenticate, authorize, baseFilter } = require('../middleware/auth');
const { rules, validateBody, dateRange, ASSET_TYPES } = require('../middleware/validate');

// GET /api/transfers?from=&to=
router.get('/', authenticate, baseFilter, (req, res) => {
  const conditions = [];
  const params = [];

  if (req.baseFilter) {
    conditions.push('(t.from_base = ? OR t.to_base = ?)');
    params.push(req.baseFilter, req.baseFilter);
  }

  const dateError = dateRange(req.query, 't.date', conditions, params);
  if (dateError) return res.status(400).json({ error: dateError });

  const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : '';
  const transfers = db
    .prepare(`SELECT t.*, u.name as transferred_by_name FROM transfers t LEFT JOIN users u ON t.transferred_by = u.id ${where} ORDER BY t.date DESC, t.id DESC`)
    .all(...params);

  res.json(transfers);
});

router.post(
  '/',
  authenticate,
  authorize('admin', 'base_commander'),
  validateBody({
    asset_name: rules.text(),
    asset_type: rules.oneOf(ASSET_TYPES, { optional: true }),
    from_base: rules.base(),
    to_base: rules.base(),
    quantity: rules.quantity(),
    notes: rules.optionalText(),
  }),
  (req, res) => {
    const { asset_name, asset_type, from_base, to_base, quantity, notes } = req.body;

    if (from_base === to_base) {
      return res.status(400).json({ error: 'Source and destination base cannot be the same' });
    }

    if (req.user.role === 'base_commander' && req.user.base !== from_base) {
      return res.status(403).json({ error: 'You can only transfer assets from your own base' });
    }

    // Check stock and move it atomically
    const doTransfer = db.transaction(() => {
      const source = db.prepare('SELECT * FROM assets WHERE name = ? AND base = ?').get(asset_name, from_base);
      if (!source || source.quantity < quantity) {
        return { error: `Insufficient stock at ${from_base}. Available: ${source?.quantity ?? 0}` };
      }

      db.prepare('UPDATE assets SET quantity = quantity - ? WHERE id = ?').run(quantity, source.id);

      const dest = db.prepare('SELECT id FROM assets WHERE name = ? AND base = ?').get(asset_name, to_base);
      if (dest) {
        db.prepare('UPDATE assets SET quantity = quantity + ? WHERE id = ?').run(quantity, dest.id);
      } else {
        db.prepare('INSERT INTO assets (name, type, base, quantity, unit) VALUES (?, ?, ?, ?, ?)').run(
          asset_name, asset_type || source.type, to_base, quantity, source.unit,
        );
      }

      const result = db
        .prepare('INSERT INTO transfers (asset_id, asset_name, asset_type, from_base, to_base, quantity, transferred_by, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)')
        .run(source.id, asset_name, source.type, from_base, to_base, quantity, req.user.id, notes || null);
      return { id: result.lastInsertRowid };
    });

    const outcome = doTransfer();
    if (outcome.error) return res.status(400).json({ error: outcome.error });
    res.status(201).json({ id: outcome.id, asset_name, from_base, to_base, quantity });
  },
);

module.exports = router;
