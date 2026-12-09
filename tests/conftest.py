import pytest
from database.seed import seed_database

@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test_clinic.db")
    seed_database(path)
    return path
