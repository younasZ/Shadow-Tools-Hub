import os

# Only transient non-database files may use this directory on Vercel.
os.environ.setdefault("DATA_DIR", "/tmp/shadow-tools-hub")

required = (
    "DATABASE_URL",
    "SUPABASE_URL",
    "SUPABASE_SERVICE_ROLE_KEY",
    "ADMIN_PASSWORD_HASH",
    "SECRET_KEY",
)
missing = [name for name in required if not os.getenv(name)]
if missing:
    raise RuntimeError("Missing required Vercel environment variables: " + ", ".join(missing))

from app import app
