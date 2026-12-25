import os

# Vercel's deployment filesystem is read-only; /tmp is writable but ephemeral.
os.environ.setdefault("DATA_DIR", "/tmp/shadow-tools-hub")

from app import app
