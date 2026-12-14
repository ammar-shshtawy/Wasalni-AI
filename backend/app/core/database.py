import os
from app.core.sqlite_database import DATABASE_PATH, PROJECT_ROOT, DATABASE_DIR

CONNECTION_STRING = os.environ.get("WASALNI_SQL_CONNECTION", "DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE=WasalniDB;Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes")

class Row:
    def __init__(self, names, values):
        self.names, self.values = names, tuple(values)
    def keys(self): return self.names
    def __getitem__(self, key):
        return self.values[self.names.index(key)] if isinstance(key, str) else self.values[key]
    def __iter__(self): return iter(self.values)
    def __len__(self): return len(self.values)

class Cursor:
    def __init__(self, raw): self.raw = raw
    def execute(self, sql, params=()):
        self.raw.execute(sql, params)
        return self
    def _row(self, row):
        return None if row is None else Row([d[0] for d in self.raw.description], row)
    def fetchone(self): return self._row(self.raw.fetchone())
    def fetchall(self): return [self._row(r) for r in self.raw.fetchall()]
    def __iter__(self):
        for r in self.raw: yield self._row(r)
    @property
    def rowcount(self): return self.raw.rowcount

class Connection:
    def __init__(self, raw): self.raw = raw
    def cursor(self): return Cursor(self.raw.cursor())
    def execute(self, sql, params=()): return self.cursor().execute(sql, params)
    def commit(self): self.raw.commit()
    def rollback(self): self.raw.rollback()
    def close(self): self.raw.close()

def get_connection():
    import pyodbc
    return Connection(pyodbc.connect(CONNECTION_STRING))

def initialize_database():
    db = get_connection()
    try:
        if db.execute("SELECT OBJECT_ID('dbo.connections', 'U')").fetchone()[0] is None:
            raise RuntimeError("Run backend/scripts/migrate_sqlserver.py first")
    finally: db.close()
