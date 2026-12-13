import os
import tempfile

# Point the app at a throwaway database before any backend module is imported,
# so tests never touch whatever a local .env names.
_tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_tmp.name}/test.db"
os.environ.pop("SENTINELEVAL_PROVIDER_KEY", None)
