"""Test settings, applied before any test module imports the app (settings are read once, at first import):
a throwaway database, so officer events from one run never leak into the next, and mock mode by default."""
import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ.setdefault("DATA_MODE", "mock")
