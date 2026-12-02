const router = require('express').Router();
const { authenticate } = require('../middleware/auth');
const { BASES } = require('../config');

// GET /api/bases: the list of bases, used for the dropdowns in the app
router.get('/', authenticate, (req, res) => {
  res.json(BASES);
});

module.exports = router;
