require('dotenv').config();
const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const config = require('./config');

// Create demo users and sample assets if the database is empty.
// Render's free tier wipes the SQLite file on every restart, so this runs on each start.
require('./db/seed');

const app = express();

// Render (and most hosts) sit behind a proxy; trust it so rate limiting sees the real client IP
if (process.env.RENDER || process.env.TRUST_PROXY) {
  app.set('trust proxy', 1);
}

// Security headers (no sniffing, no framing, etc.). The API is called from another
// domain (Vercel), so allow cross-origin reads of its responses.
app.use(helmet({ crossOriginResourcePolicy: { policy: 'cross-origin' } }));

// CORS: set CORS_ORIGIN to your frontend URL(s) in production; open when not set
app.use(cors({
  origin: config.CORS_ORIGINS.length ? config.CORS_ORIGINS : true,
  credentials: true,
}));

// JSON bodies only, and small ones
app.use(express.json({ limit: '10kb' }));

app.get('/api/health', (req, res) => {
  res.json({ status: 'ok' });
});

app.use('/api/auth',         require('./routes/auth'));
app.use('/api/assets',       require('./routes/assets'));
app.use('/api/purchases',    require('./routes/purchases'));
app.use('/api/transfers',    require('./routes/transfers'));
app.use('/api/assignments',  require('./routes/assignments'));
app.use('/api/expenditures', require('./routes/expenditures'));
app.use('/api/activity',     require('./routes/activity'));
app.use('/api/bases',        require('./routes/bases'));

app.get('/', (req, res) => {
  res.send('Astra API is running');
});

// Unknown API routes
app.use('/api', (req, res) => {
  res.status(404).json({ error: 'Not found' });
});

// Errors: clear messages for bad input, no stack traces leaked to clients
app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') {
    return res.status(400).json({ error: 'Request body must be valid JSON' });
  }
  if (err.type === 'entity.too.large') {
    return res.status(413).json({ error: 'Request body is too large' });
  }
  console.error(err.stack);
  res.status(500).json({ error: 'Internal server error' });
});

const PORT = process.env.PORT || 5000;
app.listen(PORT, () => {
  console.log(`Server running on http://localhost:${PORT}`);
});
