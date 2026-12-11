"""Fare calculation: official GTFS metro fares + configurable road estimates."""
from functools import lru_cache
from app.core.database import get_connection

# DEMO ESTIMATES in EGP/km. Adjust these configuration values if local fares change.
# The road-feed does not provide official road fares.
ROAD_RATES = {
    "microbus": {"base": 3.0, "per_km": 1.8, "minimum": 5.0},
    "minibus": {"base": 3.0, "per_km": 1.7, "minimum": 5.0},
    "tomnaya": {"base": 2.5, "per_km": 1.5, "minimum": 4.0},
    "cta": {"base": 3.0, "per_km": 1.4, "minimum": 5.0},
    "default": {"base": 3.0, "per_km": 1.6, "minimum": 5.0},
}


def _road_rate(edge):
    label = " ".join(str(edge.get(k) or "") for k in ("route_short_name", "line_name", "mode_name")).lower()
    if "tomnaya" in label or "ثمانية" in label:
        return ROAD_RATES["tomnaya"]
    if "microbus" in label or "micro" in label or "ميكروباص" in label:
        return ROAD_RATES["microbus"]
    if "minibus" in label or "minibus" in label:
        return ROAD_RATES["minibus"]
    if "cta" in label or "bus" in label or "اتوبيس" in label or "أتوبيس" in label:
        return ROAD_RATES["cta"]
    return ROAD_RATES["default"]


def _metro_fare(origin_zone, destination_zone):
    if not origin_zone or not destination_zone:
        return None
    conn = get_connection()
    try:
        row = conn.execute("""
            SELECT MIN(f.price) AS price
            FROM gtfs_fare_rules r
            JOIN gtfs_fares f
              ON f.source=r.source AND f.fare_id=r.fare_id
            WHERE r.source='metro'
              AND r.origin_id=?
              AND r.destination_id=?
        """, (origin_zone, destination_zone)).fetchone()
        if row is None:
            return None
        try:
            value = row["price"]
        except (TypeError, IndexError):
            value = row[0]
        return float(value) if value is not None else None
    finally:
        conn.close()


def _edge_kind(edge):
    if edge.get("mode_name") == "Walk": return "walk"
    return "metro" if str(edge.get("mode_name") or "").lower() == "metro" or edge.get("mode_id") == 2 else "road"


def calculate_journey_fare(segments):
    """Charge one fare per boarded road line and one fare per contiguous metro ride."""
    total = 0.0
    known = True
    breakdown = []
    i = 0
    while i < len(segments):
        edge = segments[i]
        if _edge_kind(edge) == "walk":
            i += 1
            continue
        if _edge_kind(edge) == "metro":
            start = i
            while i + 1 < len(segments) and _edge_kind(segments[i + 1]) == "metro" and segments[i + 1].get("line_id") == edge.get("line_id"):
                i += 1
            first, last = segments[start], segments[i]
            # Zone IDs are attached to stop nodes by the graph builder; caller may supply them.
            origin_zone = first.get("from_zone")
            destination_zone = last.get("to_zone")
            fare = _metro_fare(origin_zone, destination_zone)
            if fare is None:
                known = False
                breakdown.append({"mode": "Metro", "fare": None, "source": "unavailable"})
            else:
                total += fare
                breakdown.append({"mode": "Metro", "fare": fare, "source": "GTFS"})
            i += 1
            continue

        # Group consecutive edges on the same public-transport line as one boarding.
        line_id = edge.get("line_id")
        distance = 0.0
        while i < len(segments) and _edge_kind(segments[i]) == "road" and segments[i].get("line_id") == line_id:
            distance += float(segments[i].get("distance") or 0)
            i += 1
        rate = _road_rate(edge)
        fare = max(rate["minimum"], rate["base"] + distance * rate["per_km"])
        fare = round(fare, 2)
        total += fare
        breakdown.append({
            "mode": edge.get("route_short_name") or edge.get("mode_name") or "Public transport",
            "fare": fare, "source": "estimated", "line_id": line_id,
        })

    return {"fare": round(total, 2) if known else None, "fare_known": known, "fare_breakdown": breakdown}
