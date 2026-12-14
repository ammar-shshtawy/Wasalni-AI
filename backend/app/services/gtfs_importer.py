import csv
import math
import zipfile
from pathlib import Path

from app.core.database import get_connection, initialize_database, PROJECT_ROOT

DATA_DIR = PROJECT_ROOT / "data" / "raw"
FEEDS = {
    "road": DATA_DIR / "cairo_public_road_transport_gtfs.zip",
    "metro": DATA_DIR / "cairo_metro_m1_m2_gtfs.zip",
}


def _read_csv(archive, filename):
    try:
        with archive.open(filename) as file:
            return list(csv.DictReader(line.decode("utf-8-sig") for line in file))
    except KeyError:
        return []


def _seconds(value):
    if not value:
        return None
    parts = value.split(":")
    if len(parts) != 3:
        return None
    try:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    except ValueError:
        return None


def _distance_km(lat1, lon1, lat2, lon2):
    radius = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def _mode_name(source, route_type):
    if source == "metro" or str(route_type) == "1":
        return "Metro"
    if str(route_type) == "2":
        return "Rail"
    if str(route_type) == "4":
        return "Ferry"
    return "Public transport"


def import_gtfs():
    """Import both supplied GTFS feeds. Re-running replaces imported feed data."""
    for source, path in FEEDS.items():
        if not path.exists():
            raise FileNotFoundError(f"GTFS file not found: {path}")

    initialize_database()
    db = get_connection()
    summary = {}

    try:
        cur = db.cursor()

        # Remove previous imported GTFS data only; retain schema and unrelated records.
        cur.execute("""
            DELETE FROM disruptions
            WHERE connection_id IN (
                SELECT connection_id FROM connections
                WHERE source IN ('road','metro')
            )
        """)
        cur.execute("DELETE FROM connections WHERE source IN ('road','metro')")
        cur.execute("DELETE FROM gtfs_frequencies")
        cur.execute("DELETE FROM gtfs_stop_times")
        cur.execute("DELETE FROM gtfs_trips")
        cur.execute("DELETE FROM gtfs_services")
        cur.execute("DELETE FROM gtfs_shapes")
        cur.execute("DELETE FROM gtfs_fare_rules")
        cur.execute("DELETE FROM gtfs_fares")
        cur.execute("DELETE FROM transport_lines WHERE source IN ('road','metro')")
        cur.execute("DELETE FROM stops WHERE source IN ('road','metro')")

        cur.execute("""
            INSERT INTO areas(area_name, country)
            SELECT 'Greater Cairo', 'Egypt' WHERE NOT EXISTS (SELECT 1 FROM areas WHERE area_name='Greater Cairo' AND country='Egypt')
        """)
        area_id = cur.execute("""
            SELECT area_id FROM areas
            WHERE area_name='Greater Cairo' AND country='Egypt'
        """).fetchone()["area_id"]

        for source, path in FEEDS.items():
            with zipfile.ZipFile(path) as archive:
                agencies = _read_csv(archive, "agency.txt")
                routes = _read_csv(archive, "routes.txt")
                stops = _read_csv(archive, "stops.txt")
                trips = _read_csv(archive, "trips.txt")
                stop_times = _read_csv(archive, "stop_times.txt")
                frequencies = _read_csv(archive, "frequencies.txt")
                calendars = _read_csv(archive, "calendar.txt")
                shapes = _read_csv(archive, "shapes.txt")
                fare_attributes = _read_csv(archive, "fare_attributes.txt")
                fare_rules = _read_csv(archive, "fare_rules.txt")

                mode_ids = {}
                route_ids = {}
                stop_ids = {}

                # Stops: preserve original GTFS stop_id as text and assign local integer IDs.
                for stop in stops:
                    external_id = stop.get("stop_id", "").strip()
                    name = (stop.get("stop_name") or external_id).strip()
                    lat = float(stop.get("stop_lat") or 0)
                    lon = float(stop.get("stop_lon") or 0)
                    zone = stop.get("zone_id") or None
                    cur.execute("""
                        INSERT INTO stops
                        (stop_name, latitude, longitude, area_id, source, external_stop_id, zone_id)
                        OUTPUT INSERTED.stop_id
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (name, lat, lon, area_id, source, external_id, zone))
                    stop_ids[external_id] = cur.fetchone()[0]

                # Routes and mode categories.
                for route in routes:
                    mode_name = _mode_name(source, route.get("route_type"))
                    if mode_name not in mode_ids:
                        cur.execute(
                            "INSERT INTO transport_modes(mode_name) SELECT ? WHERE NOT EXISTS (SELECT 1 FROM transport_modes WHERE mode_name=?)",
                            (mode_name, mode_name)
                        )
                        mode_ids[mode_name] = cur.execute(
                            "SELECT mode_id FROM transport_modes WHERE mode_name=?",
                            (mode_name,)
                        ).fetchone()["mode_id"]
                    external_route_id = route["route_id"]
                    route_name = (route.get("route_long_name") or
                                  route.get("route_short_name") or external_route_id)
                    cur.execute("""
                        INSERT INTO transport_lines
                        (line_name, mode_id, area_id, source, external_route_id,
                         route_type, route_short_name)
                        OUTPUT INSERTED.line_id
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        route_name, mode_ids[mode_name], area_id, source,
                        external_route_id, int(route.get("route_type") or 0),
                        route.get("route_short_name")
                    ))
                    route_ids[external_route_id] = cur.fetchone()[0]

                # Service calendars.
                for row in calendars:
                    cur.execute("""
                        INSERT INTO gtfs_services
                        (service_id, source, monday, tuesday, wednesday, thursday,
                         friday, saturday, sunday, start_date, end_date)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        row["service_id"], source,
                        row.get("monday"), row.get("tuesday"), row.get("wednesday"),
                        row.get("thursday"), row.get("friday"), row.get("saturday"),
                        row.get("sunday"), row.get("start_date"), row.get("end_date")
                    ))

                # Trip records.
                trip_route = {}
                for trip in trips:
                    local_route_id = route_ids.get(trip["route_id"])
                    if local_route_id is None:
                        continue
                    trip_id = trip["trip_id"]
                    trip_route[trip_id] = local_route_id
                    cur.execute("""
                        INSERT INTO gtfs_trips
                        (trip_external_id, source, route_id, service_id,
                         headsign, direction_id, shape_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        trip_id, source, local_route_id, trip.get("service_id"),
                        trip.get("trip_headsign"), trip.get("direction_id"),
                        trip.get("shape_id")
                    ))

                # Stop times and ordered trip stops.
                grouped = {}
                for row in stop_times:
                    trip_id = row.get("trip_id")
                    local_stop_id = stop_ids.get(row.get("stop_id"))
                    if trip_id not in trip_route or local_stop_id is None:
                        continue
                    seq = int(row.get("stop_sequence") or 0)
                    arrival = row.get("arrival_time") or None
                    departure = row.get("departure_time") or arrival
                    cur.execute("""
                        INSERT INTO gtfs_stop_times
                        (trip_external_id, stop_id, stop_sequence, arrival_time,
                         departure_time, arrival_seconds, departure_seconds)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (trip_id, local_stop_id, seq, arrival, departure,
                          _seconds(arrival), _seconds(departure)))
                    grouped.setdefault(trip_id, []).append({
                        "stop_id": local_stop_id,
                        "arrival": arrival,
                        "departure": departure,
                        "arrival_seconds": _seconds(arrival),
                        "departure_seconds": _seconds(departure),
                    })

                # Metro fare data and zone-based fare rules (road fare remains NULL).
                for fare in fare_attributes:
                    cur.execute("""
                        INSERT INTO gtfs_fares(source, fare_id, price, currency, payment_method, transfers)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (source, fare["fare_id"], float(fare["price"]),
                          fare.get("currency_type"), fare.get("payment_method"),
                          fare.get("transfers") or None))
                for rule in fare_rules:
                    cur.execute("""
                        INSERT INTO gtfs_fare_rules(source, fare_id, origin_id, destination_id)
                        VALUES (?, ?, ?, ?)
                    """, (source, rule["fare_id"], rule.get("origin_id"),
                          rule.get("destination_id")))

                # Frequency windows.
                for freq in frequencies:
                    if freq.get("trip_id") in trip_route:
                        cur.execute("""
                            INSERT INTO gtfs_frequencies
                            (trip_external_id, start_time, end_time, headway_secs)
                            VALUES (?, ?, ?, ?)
                        """, (freq["trip_id"], freq["start_time"], freq["end_time"],
                              int(freq["headway_secs"])))

                # Shape geometry points.
                for point in shapes:
                    cur.execute("""
                        INSERT INTO gtfs_shapes
                        (source, shape_id, point_sequence, latitude, longitude)
                        VALUES (?, ?, ?, ?, ?)
                    """, (source, point["shape_id"], int(point["shape_pt_sequence"]),
                          float(point["shape_pt_lat"]), float(point["shape_pt_lon"])))

                # Create directed edges between consecutive stops in each trip.
                # Durations are minutes derived from GTFS stop times.
                edge_count = 0
                for trip_id, sequence in grouped.items():
                    sequence.sort(key=lambda item: item["arrival_seconds"]
                                  if item["arrival_seconds"] is not None else 10**15)
                    local_route_id = trip_route[trip_id]
                    route_row = cur.execute("""
                        SELECT mode_id FROM transport_lines WHERE line_id=?
                    """, (local_route_id,)).fetchone()
                    mode_id = route_row["mode_id"]
                    for first, second in zip(sequence, sequence[1:]):
                        if first["stop_id"] == second["stop_id"]:
                            continue
                        lat1, lon1 = cur.execute(
                            "SELECT latitude, longitude FROM stops WHERE stop_id=?",
                            (first["stop_id"],)
                        ).fetchone()
                        lat2, lon2 = cur.execute(
                            "SELECT latitude, longitude FROM stops WHERE stop_id=?",
                            (second["stop_id"],)
                        ).fetchone()
                        distance = _distance_km(lat1, lon1, lat2, lon2)
                        dep = first["departure_seconds"]
                        arr = second["arrival_seconds"]
                        duration = max(0.1, (arr - dep) / 60) if dep is not None and arr is not None and arr >= dep else max(0.1, distance * 3)
                        # Fare rules are journey-level zone fares, not per-edge fares.
                        # Keep connection fare NULL; journey pricing will use origin/destination zones.
                        fare = None
                        cur.execute("""
                            INSERT INTO connections
                            (from_stop, to_stop, line_id, mode_id, distance, duration,
                             fare, waiting_time, trip_external_id, departure_time,
                             arrival_time, source)
                            VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?)
                        """, (
                            first["stop_id"], second["stop_id"], local_route_id,
                            mode_id, distance, duration, fare, trip_id,
                            first["departure"], second["arrival"], source
                        ))
                        edge_count += 1

                summary[source] = {
                    "stops": len(stops),
                    "routes": len(routes),
                    "trips": len(trips),
                    "stop_times": len(stop_times),
                    "connections_created": edge_count,
                    "frequencies": len(frequencies),
                    "shapes": len(shapes),
                }

        db.commit()
        return summary
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    result = import_gtfs()
    print("GTFS import completed.")
    for feed, stats in result.items():
        print(f"{feed}: {stats}")
