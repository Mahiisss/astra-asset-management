const router = require('express').Router();
const db = require('../db/database');
const { authenticate, authorize, baseFilter } = require('../middleware/auth');
const { rules, validateBody, dateRange } = require('../middleware/validate');

// GET /api/assignments?from=&to=
router.get('/', authenticate, baseFilter, (req, res) => {
  const conditions = [];
  const params = [];

  if (req.baseFilter) {
    conditions.push('a.base = ?');
    params.push(req.baseFilter);
  }

  const dateError = dateRange(req.query, 'a.date', conditions, params);
  if (dateError) return res.status(400).json({ error: dateError });

  const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : '';
  const assignments = db
    .prepare(`SELECT a.*, u.name as assigned_by_name FROM assignments a LEFT JOIN users u ON a.assigned_by = u.id ${where} ORDER BY a.date DESC, a.id DESC`)
    .all(...params);

  res.json(assignments);
});

router.post(
  '/',
  authenticate,
  authorize('admin', 'base_commander'),
  validateBody({
    asset_name: rules.text(),
    base: rules.base(),
    assigned_to: rules.text(),
    quantity: rules.quantity(),
    notes: rules.optionalText(),
  }),
  (req, res) => {
    const { asset_name, base, assigned_to, quantity, notes } = req.body;

    if (req.user.role === 'base_commander' && req.user.base !== base) {
      return res.status(403).json({ error: 'You can only assign assets from your own base' });
    }

    const doAssign = db.transaction(() => {
      const asset = db.prepare('SELECT * FROM assets WHERE name = ? AND base = ?').get(asset_name, base);
      if (!asset || asset.quantity < quantity) {
        return { error: `Insufficient stock. Available: ${asset?.quantity ?? 0}` };
      }

      db.prepare('UPDATE assets SET quantity = quantity - ? WHERE id = ?').run(quantity, asset.id);

      const result = db
        .prepare('INSERT INTO assignments (asset_id, asset_name, base, assigned_to, quantity, assigned_by, notes) VALUES (?, ?, ?, ?, ?, ?, ?)')
        .run(asset.id, asset_name, base, assigned_to, quantity, req.user.id, notes || null);
      return { id: result.lastInsertRowid };
    });

    const outcome = doAssign();
    if (outcome.error) return res.status(400).json({ error: outcome.error });
    res.status(201).json({ id: outcome.id });
  },
);

// PATCH /api/assignments/:id/return: mark as returned
router.patch('/:id/return', authenticate, authorize('admin', 'base_commander'), (req, res) => {
  const assignment = db.prepare('SELECT * FROM assignments WHERE id = ?').get(req.params.id);
  if (!assignment) return res.status(404).json({ error: 'Assignment not found' });

  if (req.user.role === 'base_commander' && req.user.base !== assignment.base) {
    return res.status(403).json({ error: 'You can only return assignments from your own base' });
  }
  if (assignment.returned) return res.status(400).json({ error: 'Already returned' });

  db.transaction(() => {
    db.prepare('UPDATE assignments SET returned = 1 WHERE id = ?').run(assignment.id);
    db.prepare('UPDATE assets SET quantity = quantity + ? WHERE name = ? AND base = ?')
      .run(assignment.quantity, assignment.asset_name, assignment.base);
  })();

  res.json({ message: 'Returned successfully' });
});

module.exports = router;
