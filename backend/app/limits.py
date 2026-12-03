"""All limits in ONE place. The React app mirrors the validation ones in src/limits.js."""

# ---- Input limits (validation) ----
USERNAME_MIN = 3
USERNAME_MAX = 30
USERNAME_PATTERN = r"^[A-Za-z0-9_]+$"
EMAIL_MAX = 190
PASSWORD_MIN = 8
PASSWORD_MAX_BYTES = 72          # bcrypt only uses the first 72 bytes
NAME_MAX = 80
AGE_MIN = 1
AGE_MAX = 120
CONTACT_PATTERN = r"^[0-9+\-\s()]{7,20}$"
BIO_MAX = 500
INTERESTS_MAX_COUNT = 15
INTEREST_MAX_LEN = 30

# ---- Session limits ----
SESSION_TTL_SECONDS = 7 * 24 * 3600   # 7 days, sliding (renewed on every request)
TOKEN_BYTES = 32                      # 32 random bytes = 64 hex characters

# ---- Rate limit (brute-force protection on login) ----
LOGIN_MAX_FAILURES = 10
LOGIN_WINDOW_SECONDS = 15 * 60

# ---- Request size limit ----
MAX_BODY_BYTES = 64 * 1024            # 64 KB is plenty for these JSON bodies
