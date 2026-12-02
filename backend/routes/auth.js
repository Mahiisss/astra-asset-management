const router = require('express').Router();
const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const rateLimit = require('express-rate-limit');
const db = require('../db/database');
const { authenticate } = require('../middleware/auth');
const { JWT_SECRET, JWT_EXPIRES_IN, LOGIN_RATE_LIMIT } = require('../config');

// Slow down password guessing: only FAILED attempts count, per IP, per 15 minutes
const loginLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: LOGIN_RATE_LIMIT,
  skipSuccessfulRequests: true,
  standardHeaders: 'draft-7',
  legacyHeaders: false,
  message: { error: 'Too many failed login attempts. Please try again in 15 minutes.' },
});

// Checked against when the email doesn't exist, so a wrong email takes as long to
// reject as a wrong password (otherwise response time would reveal which emails exist)
const DUMMY_HASH = bcrypt.hashSync('not-a-real-password', 10);

// POST /api/auth/login
router.post('/login', loginLimiter, (req, res) => {
  const { email, password } = req.body || {};

  if (typeof email !== 'string' || typeof password !== 'string' || !email.trim() || !password) {
    return res.status(400).json({ error: 'Email and password are required' });
  }
  if (email.length > 254 || password.length > 128) {
    return res.status(400).json({ error: 'Invalid credentials' });
  }

  // Emails are matched case-insensitively
  const user = db.prepare('SELECT * FROM users WHERE email = ? COLLATE NOCASE').get(email.trim());
  // Same message whether the email or the password is wrong, so emails can't be discovered
  const passwordOk = bcrypt.compareSync(password, user ? user.password : DUMMY_HASH);
  if (!user || !passwordOk) {
    return res.status(401).json({ error: 'Invalid credentials' });
  }

  const profile = { id: user.id, name: user.name, email: user.email, role: user.role, base: user.base };
  const token = jwt.sign(profile, JWT_SECRET, { expiresIn: JWT_EXPIRES_IN });

  res.json({ token, user: profile });
});

// GET /api/auth/me: the current user, from the token
router.get('/me', authenticate, (req, res) => {
  const { id, name, email, role, base } = req.user;
  res.json({ id, name, email, role, base });
});

module.exports = router;
