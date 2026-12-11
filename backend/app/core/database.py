import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATABASE_DIR = PROJECT_ROOT / "data" / "database"
DATABASE_PATH = DATABASE_DIR / "wasalni.db"


def get_connection():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    """Create/upgrade the Wasalni database for GTFS-backed routing."""
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = OFF")
    try:
        cur = connection.cursor()

        # Base tables retained from the original project.
        cur.execute("""
            CREATE TABLE IF NOT EXISTS areas (
                area_id INTEGER PRIMARY KEY AUTOINCREMENT,
                area_name TEXT NOT NULL,
                country TEXT NOT NULL,
                UNIQUE(area_name, country)
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS stops (
                stop_id INTEGER PRIMARY KEY AUTOINCREMENT,
                stop_name TEXT NOT NULL,
                latitude REAL NOT NULL CHECK(latitude BETWEEN -90 AND 90),
                longitude REAL NOT NULL CHECK(longitude BETWEEN -180 AND 180),
                area_id INTEGER NOT NULL,
                FOREIGN KEY (area_id) REFERENCES areas(area_id) ON DELETE RESTRICT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS transport_modes (
                mode_id INTEGER PRIMARY KEY AUTOINCREMENT,
                mode_name TEXT NOT NULL UNIQUE
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS transport_lines (
                line_id INTEGER PRIMARY KEY AUTOINCREMENT,
                line_name TEXT NOT NULL,
                mode_id INTEGER NOT NULL,
                area_id INTEGER NOT NULL,
                FOREIGN KEY (mode_id) REFERENCES transport_modes(mode_id),
                FOREIGN KEY (area_id) REFERENCES areas(area_id)
            )
        """)

        # SQLite cannot change NOT NULL to nullable using ALTER TABLE.
        # Rebuild only when the legacy connections.fare column is NOT NULL.
        existing = cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='connections'"
        ).fetchone()
        if existing:
            info = cur.execute("PRAGMA table_info(connections)").fetchall()
            fare_col = next((row for row in info if row[1] == "fare"), None)
            if fare_col and fare_col[3] == 1:
                cur.execute("DROP TABLE IF EXISTS disruptions")
                cur.execute("ALTER TABLE connections RENAME TO connections_legacy")
                cur.execute("""
                    CREATE TABLE connections (
                        connection_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        from_stop INTEGER NOT NULL,
                        to_stop INTEGER NOT NULL,
                        line_id INTEGER,
                        mode_id INTEGER NOT NULL,
                        distance REAL NOT NULL CHECK(distance >= 0),
                        duration REAL NOT NULL CHECK(duration >= 0),
                        fare REAL,
                        waiting_time REAL NOT NULL DEFAULT 0 CHECK(waiting_time >= 0),
                        trip_external_id TEXT,
                        departure_time TEXT,
                        arrival_time TEXT,
                        source TEXT,
                        FOREIGN KEY (from_stop) REFERENCES stops(stop_id),
                        FOREIGN KEY (to_stop) REFERENCES stops(stop_id),
                        FOREIGN KEY (line_id) REFERENCES transport_lines(line_id),
                        FOREIGN KEY (mode_id) REFERENCES transport_modes(mode_id),
                        CHECK(from_stop != to_stop)
                    )
                """)
                legacy_cols = {row[1] for row in cur.execute("PRAGMA table_info(connections_legacy)")}
                required = ["connection_id","from_stop","to_stop","line_id","mode_id","distance","duration","fare","waiting_time"]
                if all(col in legacy_cols for col in required):
                    cur.execute("""
                        INSERT INTO connections
                        (connection_id, from_stop, to_stop, line_id, mode_id,
                         distance, duration, fare, waiting_time)
                        SELECT connection_id, from_stop, to_stop, line_id, mode_id,
                               distance, duration, fare, waiting_time
                        FROM connections_legacy
                    """)
                cur.execute("DROP TABLE connections_legacy")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS connections (
                connection_id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_stop INTEGER NOT NULL,
                to_stop INTEGER NOT NULL,
                line_id INTEGER,
                mode_id INTEGER NOT NULL,
                distance REAL NOT NULL CHECK(distance >= 0),
                duration REAL NOT NULL CHECK(duration >= 0),
                fare REAL,
                waiting_time REAL NOT NULL DEFAULT 0 CHECK(waiting_time >= 0),
                trip_external_id TEXT,
                departure_time TEXT,
                arrival_time TEXT,
                source TEXT,
                FOREIGN KEY (from_stop) REFERENCES stops(stop_id),
                FOREIGN KEY (to_stop) REFERENCES stops(stop_id),
                FOREIGN KEY (line_id) REFERENCES transport_lines(line_id),
                FOREIGN KEY (mode_id) REFERENCES transport_modes(mode_id),
                CHECK(from_stop != to_stop)
            )
        """)
        # Add metadata columns to existing tables without deleting existing records.
        for table, columns in {
            "stops": [
                ("source", "TEXT"), ("external_stop_id", "TEXT"), ("zone_id", "TEXT")
            ],
            "transport_lines": [
                ("source", "TEXT"), ("external_route_id", "TEXT"),
                ("route_type", "INTEGER"), ("route_short_name", "TEXT")
            ],
            "connections": [
                ("trip_external_id", "TEXT"), ("departure_time", "TEXT"),
                ("arrival_time", "TEXT"), ("source", "TEXT")
            ],
        }.items():
            present = {row[1] for row in cur.execute(f"PRAGMA table_info({table})")}
            for name, declaration in columns:
                if name not in present:
                    cur.execute(f"ALTER TABLE {table} ADD COLUMN {name} {declaration}")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS disruptions (
                disruption_id INTEGER PRIMARY KEY AUTOINCREMENT,
                connection_id INTEGER NOT NULL,
                disruption_type TEXT NOT NULL,
                extra_delay REAL NOT NULL DEFAULT 0 CHECK(extra_delay >= 0),
                is_blocked INTEGER NOT NULL DEFAULT 0 CHECK(is_blocked IN (0,1)),
                is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
                FOREIGN KEY (connection_id) REFERENCES connections(connection_id)
                    ON DELETE RESTRICT
            )
        """)
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS gtfs_trips (
                trip_external_id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                route_id INTEGER NOT NULL,
                service_id TEXT,
                headsign TEXT,
                direction_id TEXT,
                shape_id TEXT,
                FOREIGN KEY (route_id) REFERENCES transport_lines(line_id)
            );
            CREATE TABLE IF NOT EXISTS gtfs_stop_times (
                trip_external_id TEXT NOT NULL,
                stop_id INTEGER NOT NULL,
                stop_sequence INTEGER NOT NULL,
                arrival_time TEXT,
                departure_time TEXT,
                arrival_seconds INTEGER,
                departure_seconds INTEGER,
                PRIMARY KEY (trip_external_id, stop_sequence),
                FOREIGN KEY (trip_external_id) REFERENCES gtfs_trips(trip_external_id)
                    ON DELETE CASCADE,
                FOREIGN KEY (stop_id) REFERENCES stops(stop_id)
            );
            CREATE TABLE IF NOT EXISTS gtfs_frequencies (
                frequency_id INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_external_id TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                headway_secs INTEGER NOT NULL,
                FOREIGN KEY (trip_external_id) REFERENCES gtfs_trips(trip_external_id)
                    ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS gtfs_services (
                service_id TEXT NOT NULL,
                source TEXT NOT NULL,
                monday INTEGER, tuesday INTEGER, wednesday INTEGER,
                thursday INTEGER, friday INTEGER, saturday INTEGER, sunday INTEGER,
                start_date TEXT, end_date TEXT,
                PRIMARY KEY (source, service_id)
            );
            CREATE TABLE IF NOT EXISTS gtfs_shapes (
                source TEXT NOT NULL,
                shape_id TEXT NOT NULL,
                point_sequence INTEGER NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                PRIMARY KEY (source, shape_id, point_sequence)
            );
            CREATE TABLE IF NOT EXISTS gtfs_fares (
                source TEXT NOT NULL,
                fare_id TEXT NOT NULL,
                price REAL,
                currency TEXT,
                payment_method INTEGER,
                transfers INTEGER,
                PRIMARY KEY (source, fare_id)
            );
            CREATE TABLE IF NOT EXISTS gtfs_fare_rules (
                source TEXT NOT NULL,
                fare_id TEXT NOT NULL,
                origin_id TEXT,
                destination_id TEXT,
                FOREIGN KEY (source, fare_id) REFERENCES gtfs_fares(source, fare_id)
            );
        """)
        cur.executescript("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_stops_source_external
                ON stops(source, external_stop_id);
            CREATE UNIQUE INDEX IF NOT EXISTS idx_lines_source_external
                ON transport_lines(source, external_route_id);
            CREATE INDEX IF NOT EXISTS idx_connections_from ON connections(from_stop);
            CREATE INDEX IF NOT EXISTS idx_connections_to ON connections(to_stop);
            CREATE INDEX IF NOT EXISTS idx_connections_trip ON connections(trip_external_id);
            CREATE INDEX IF NOT EXISTS idx_stop_times_stop ON gtfs_stop_times(stop_id);
            CREATE INDEX IF NOT EXISTS idx_disruptions_connection
                ON disruptions(connection_id);
        """)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
