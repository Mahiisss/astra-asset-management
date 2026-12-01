const router = require('express').Router();
const db = require('../db/database');
const { authenticate, authorize, baseFilter } = require('../middleware/auth');
const { rules, validateBody, dateRange, ASSET_TYPES, UNITS } = require('../middleware/validate');

// GET /api/purchases?base=&from=&to=
router.get('/', authenticate, baseFilter, (req, res) => {
  const conditions = [];
  const params = [];

  if (req.baseFilter) {
    conditions.push('p.base = ?');
    params.push(req.baseFilter);
  } else if (req.query.base) {
    conditions.push('p.base = ?');
    params.push(req.query.base);
  }

  const dateError = dateRange(req.query, 'p.date', conditions, params);
  if (dateError) return res.status(400).json({ error: dateError });

  const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : '';
  const rows = db
    .prepare(`SELECT p.*, u.name as buyer_name FROM purchases p LEFT JOIN users u ON p.purchased_by = u.id ${where} ORDER BY p.date DESC, p.id DESC`)
    .all(...params);
  res.json(rows);
});

// POST /api/purchases: record a new purchase
router.post(
  '/',
  authenticate,
  authorize('admin', 'base_commander'),
  validateBody({
    asset_name: rules.text(),
    asset_type: rules.oneOf(ASSET_TYPES),
    base: rules.text(),
    quantity: rules.quantity(),
    unit: rules.oneOf(UNITS, { optional: true }),
    notes: rules.optionalText(),
  }),
  (req, res) => {
    const { asset_name, asset_type, base, quantity, unit, notes } = req.body;

    if (req.user.role === 'base_commander' && req.user.base !== base) {
      return res.status(403).json({ error: 'You can only purchase for your own base' });
    }

    // Add to existing stock or create the asset, and record the purchase, all in one transaction
    const record = db.transaction(() => {
      const existing = db.prepare('SELECT id FROM assets WHERE name = ? AND base = ?').get(asset_name, base);

      let assetId;
      if (existing) {
        db.prepare('UPDATE assets SET quantity = quantity + ? WHERE id = ?').run(quantity, existing.id);
        assetId = existing.id;
      } else {
        assetId = db
          .prepare('INSERT INTO assets (name, type, base, quantity, unit) VALUES (?, ?, ?, ?, ?)')
          .run(asset_name, asset_type, base, quantity, unit || 'units').lastInsertRowid;
      }

      return db
        .prepare('INSERT INTO purchases (asset_id, asset_name, asset_type, base, quantity, unit, purchased_by, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)')
        .run(assetId, asset_name, asset_type, base, quantity, unit || 'units', req.user.id, notes || null);
    });

    const result = record();
    res.status(201).json({ id: result.lastInsertRowid, asset_name, base, quantity });
  },
);

module.exports = router;
