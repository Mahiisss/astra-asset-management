// One place for settings, so login (signing tokens) and the auth middleware
// (checking tokens) always use the same secret.

let jwtSecret = process.env.JWT_SECRET;

if (!jwtSecret) {
  if (process.env.NODE_ENV === 'production') {
    console.error('JWT_SECRET must be set in production. Refusing to start.');
    process.exit(1);
  }
  jwtSecret = 'dev-only-secret-do-not-use-in-production';
  console.warn('JWT_SECRET is not set: using a development-only secret.');
}

module.exports = {
  JWT_SECRET: jwtSecret,
  JWT_EXPIRES_IN: '8h',
  // Failed login attempts allowed per IP address in 15 minutes
  LOGIN_RATE_LIMIT: Number(process.env.LOGIN_RATE_LIMIT) || 10,
  // The bases the system knows about. Set BASES="Alpha Base,Bravo Base,Charlie Base" to change them.
  BASES: (process.env.BASES || 'Alpha Base,Bravo Base').split(',').map((s) => s.trim()).filter(Boolean),
  // Comma-separated list of allowed frontend origins. Empty = allow all (handy for local dev).
  CORS_ORIGINS: (process.env.CORS_ORIGIN || '').split(',').map((s) => s.trim()).filter(Boolean),
};
