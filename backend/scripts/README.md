# SQL Server migration (local development)
From the project root with the existing virtual environment active, stop the backend, extract the update over the project, then run:

```powershell
python backend/scripts/migrate_sqlserver.py D:/Wasalni_Backup/wasalni_backup.db
$env:PYTHONPATH = "backend"
python -m pytest backend/tests -q
```

The migration refuses a nonempty target and rolls back on errors. It reads the SQLite backup without modifying it and compares all copied rows. Do not rerun the GTFS importer as part of migration. The original SQLite implementation is retained as reference only; runtime uses SQL Server. To roll back the application, restore Backend-Current.zip over the project. The original SQLite file is untouched.

The default connection is localhost/WasalniDB using Windows authentication and ODBC 18. For deployment set WASALNI_SQL_CONNECTION to the server-specific connection string, with certificate verification and appropriate credentials. Developer edition is for development/testing only. Text columns use Unicode NVARCHAR(200), sufficient for the supplied snapshot; future longer GTFS values may require schema changes. SQL Server integration and importer execution require local testing.
