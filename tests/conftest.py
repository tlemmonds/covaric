"""Shared pytest setup: isolate the SQLite DB to a throwaway temp file.

Set before any test imports the app, so the persistence layer never touches a
real ``covaric.db`` in the working tree.
"""

import os
import tempfile

os.environ["COVARIC_DB_PATH"] = os.path.join(
    tempfile.mkdtemp(prefix="covaric_test_"), "test.db"
)

import pytest  # noqa: E402


@pytest.fixture
def clean_db():
    """Empty projects/models tables before a test that exercises persistence."""
    from covaric.api import store

    store.init_db()
    with store._conn() as c:  # noqa: SLF001 - test helper
        c.execute("DELETE FROM models")
        c.execute("DELETE FROM projects")
    yield store
