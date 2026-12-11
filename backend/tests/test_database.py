from contextlib import closing
from app.core.database import get_connection, DATABASE_PATH


def test_network_database():
    assert DATABASE_PATH.is_file()
    with closing(get_connection()) as db:
        assert db.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
        assert db.execute('SELECT COUNT(*) FROM stops').fetchone()[0] >= 3105
        assert db.execute('SELECT COUNT(*) FROM connections').fetchone()[0] > 0
