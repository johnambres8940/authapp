// Mirror of backend/app/limits.py. The backend ALWAYS checks again; these give instant feedback.
export const LIMITS = {
  USERNAME_MIN: 3,
  USERNAME_MAX: 30,
  USERNAME_PATTERN: /^[A-Za-z0-9_]+$/,
  EMAIL_MAX: 190,
  PASSWORD_MIN: 8,
  PASSWORD_MAX: 72,
  NAME_MAX: 80,
  AGE_MIN: 1,
  AGE_MAX: 120,
  CONTACT_MAX: 20,
  BIO_MAX: 500,
  INTERESTS_MAX_COUNT: 15,
  INTEREST_MAX_LEN: 30,
}
