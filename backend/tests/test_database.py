from contextlib import closing
from app.core.database import get_connection, DATABASE_PATH


def test_network_database():
    with closing(get_connection()) as db:
        assert db.execute('SELECT DB_NAME()').fetchone()[0] == 'WasalniDB'
        assert db.execute('SELECT COUNT(*) FROM stops').fetchone()[0] >= 3105
        assert db.execute('SELECT COUNT(*) FROM connections').fetchone()[0] > 0
