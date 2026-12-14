"""One-time transactional migration; never overwrites an existing SQL database."""
import argparse
import sqlite3
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.database import CONNECTION_STRING
import pyodbc


def migrate(path):
    source = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    target = pyodbc.connect(CONNECTION_STRING)
    try:
        if source.execute('PRAGMA quick_check').fetchone()[0] != 'ok' or source.execute('PRAGMA foreign_key_check').fetchone():
            raise RuntimeError('Source integrity check failed')
        cur = target.cursor()
        if cur.execute('SELECT COUNT(*) FROM sys.tables').fetchone()[0]:
            raise RuntimeError('Target must be empty; no existing tables will be overwritten')
        tables = source.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name!='sqlite_sequence' ORDER BY rowid").fetchall()
        schema = Path(__file__).with_name('schema.sql').read_text().split(';')
        for statement in schema:
            if statement.strip(): cur.execute(statement)
        for table, ddl in tables:
            info = source.execute(f'PRAGMA table_info([{table}])').fetchall()
            cols = [r[1] for r in info]
            columns = ','.join(f'[{x}]' for x in cols)
            query = f'SELECT {columns} FROM [{table}]'
            identity = 'AUTOINCREMENT' in ddl
            if identity: cur.execute(f'SET IDENTITY_INSERT dbo.[{table}] ON')
            reader = source.execute(query)
            insert = f'INSERT INTO dbo.[{table}] ({columns}) VALUES ({",".join("?" for _ in cols)})'
            cur.setinputsizes([({"TEXT": pyodbc.SQL_WVARCHAR, "INTEGER": pyodbc.SQL_INTEGER, "REAL": pyodbc.SQL_DOUBLE}[r[2]], 200 if r[2] == "TEXT" else 0, 0) for r in info])
            cur.fast_executemany = True
            while batch := reader.fetchmany(2000): cur.executemany(insert, batch)
            cur.fast_executemany = False
            cur.setinputsizes([])
            if identity: cur.execute(f'SET IDENTITY_INSERT dbo.[{table}] OFF')
            # Compare every value, including duplicate rows and NULLs.
            expected = Counter(source.execute(query))
            actual = Counter(tuple(r) for r in cur.execute(query))
            if expected != actual: raise RuntimeError(f'Data mismatch: {table}')
            print(f'{table}: {sum(expected.values()):,} rows verified', flush=True)
            del expected, actual
        target.commit()
        print('Migration successful: all tables and values verified.')
    except Exception:
        target.rollback()
        raise
    finally:
        target.close(); source.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    migrate(parser.parse_args().source)
