from app.routing.fare import calculate_journey_fare


def journey_metrics(segments, node_data=None):
    duration = sum(float(e.get("duration") or 0) for e in segments)
    waiting = sum(float(e.get("waiting_time") or 0) for e in segments)
    transfers = 0
    previous = None
    distance = 0.0
    for edge in segments:
        current = (edge.get("mode_id"), edge.get("line_id"))
        if edge.get("mode_name") != "Walk":
            if previous is not None and current != previous: transfers += 1
            previous = current
        elif previous is not None:
            previous = (None, None)
        distance += float(edge.get("distance") or 0)

    enriched = []
    for edge in segments:
        item = dict(edge)
        if node_data:
            a = node_data.get(edge["from_node"], {})
            b = node_data.get(edge["to_node"], {})
            item["from_zone"] = a.get("zone_id")
            item["to_zone"] = b.get("zone_id")
        enriched.append(item)

    fare_info = calculate_journey_fare(enriched)
    return {
        "duration": duration,
        "waiting_time": waiting,
        "total_time": duration + waiting,
        "fare": fare_info["fare"],
        "fare_known": fare_info["fare_known"],
        "fare_breakdown": fare_info["fare_breakdown"],
        "transfers": transfers,
        "distance": distance,
    }
