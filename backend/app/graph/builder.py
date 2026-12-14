from app.algorithms.astar import haversine_distance
from app.core.database import get_connection
from app.graph.transportation_graph import TransportationGraph


def build_transportation_graph():
    graph = TransportationGraph()
    connection = get_connection()
    try:
        cursor = connection.cursor()
        stops = cursor.execute("""
            SELECT stop_id, stop_name, latitude, longitude, area_id, zone_id, source
            FROM stops ORDER BY stop_id
        """).fetchall()

        for stop in stops:
            graph.add_node(
                node_id=stop["stop_id"], name=stop["stop_name"],
                latitude=stop["latitude"], longitude=stop["longitude"],
                area_id=stop["area_id"], zone_id=stop["zone_id"],
                source=stop["source"],
            )

        edges = cursor.execute("""
            SELECT c.connection_id, c.from_stop, c.to_stop, c.mode_id,
                   c.line_id, c.distance, c.duration, c.fare, c.waiting_time,
                   c.source,
                   tl.line_name, tl.route_short_name,
                   tm.mode_name,
                   COALESCE(SUM(CASE WHEN d.is_active=1 THEN d.extra_delay ELSE 0 END), 0) AS extra_delay,
                   MAX(CASE WHEN d.is_active=1 THEN d.is_blocked ELSE 0 END) AS is_blocked
            FROM connections c
            LEFT JOIN disruptions d ON c.connection_id=d.connection_id
            LEFT JOIN transport_lines tl ON c.line_id=tl.line_id
            LEFT JOIN transport_modes tm ON c.mode_id=tm.mode_id
            GROUP BY c.connection_id, c.from_stop, c.to_stop, c.mode_id, c.line_id, c.distance, c.duration, c.fare, c.waiting_time, c.source, tl.line_name, tl.route_short_name, tm.mode_name
            ORDER BY c.connection_id
        """).fetchall()

        waits = {r[0]:r[1] for r in cursor.execute("""SELECT t.route_id, AVG(CAST(f.headway_secs AS FLOAT))/120.0 FROM gtfs_frequencies f JOIN gtfs_trips t ON t.trip_external_id=f.trip_external_id GROUP BY t.route_id""")}
        for edge in edges:
            if edge["is_blocked"]:
                continue
            graph.add_edge(
                from_node=edge["from_stop"], to_node=edge["to_stop"],
                connection_id=edge["connection_id"], mode_id=edge["mode_id"],
                line_id=edge["line_id"], distance=edge["distance"],
                duration=float(edge["duration"] or 0) + float(edge["extra_delay"] or 0),
                fare=edge["fare"], waiting_time=edge["waiting_time"] or waits.get(edge["line_id"], 0),
                mode_name=edge["mode_name"], line_name=edge["line_name"],
                route_short_name=edge["route_short_name"], source=edge["source"],
            )
        # Nearby stops are connected by estimated walking links, not road navigation.
        nodes=list(graph.nodes_data.items())
        for i,(a,x) in enumerate(nodes):
            for b,y in nodes[i+1:]:
                if x['area_id']!=y['area_id'] or abs(x['latitude']-y['latitude'])>.004 or abs(x['longitude']-y['longitude'])>.005: continue
                if x['source']==y['source']=='road': continue
                d=haversine_distance(x['latitude'],x['longitude'],y['latitude'],y['longitude'])
                if d>.35: continue
                for u,v in ((a,b),(b,a)):
                    graph.add_edge(u,v,-(u*1000000+v),0,None,d,max(0.5,d*15),0,0,'Walk',source='estimated')
        return graph
    finally:
        connection.close()
