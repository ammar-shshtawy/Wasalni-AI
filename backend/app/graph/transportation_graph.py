class TransportationGraph:
    def __init__(self):
        self.adjacency_list = {}
        self.nodes_data = {}

    def add_node(self, node_id, name=None, latitude=None, longitude=None,
                 area_id=None, zone_id=None, source=None):
        self.adjacency_list.setdefault(node_id, [])
        data = self.nodes_data.setdefault(node_id, {
            "stop_id": node_id, "name": None, "latitude": None,
            "longitude": None, "area_id": None, "zone_id": None,
            "source": None,
        })
        for key, value in {
            "name": name, "latitude": latitude, "longitude": longitude,
            "area_id": area_id, "zone_id": zone_id, "source": source,
        }.items():
            if value is not None:
                data[key] = value

    def add_edge(self, from_node, to_node, connection_id, mode_id, line_id,
                 distance, duration, fare=None, waiting_time=0,
                 mode_name=None, line_name=None, route_short_name=None,
                 source=None):
        self.add_node(from_node)
        self.add_node(to_node)
        self.adjacency_list[from_node].append({
            "connection_id": connection_id,
            "from_node": from_node,
            "to_node": to_node,
            "mode_id": mode_id,
            "line_id": line_id,
            "distance": float(distance or 0),
            "duration": float(duration or 0),
            "fare": fare,
            "waiting_time": float(waiting_time or 0),
            "mode_name": mode_name,
            "line_name": line_name,
            "route_short_name": route_short_name,
            "source": source,
        })

    def get_neighbors(self, node_id):
        return self.adjacency_list.get(node_id, [])

    def get_nodes(self):
        return list(self.adjacency_list.keys())

    def get_node_data(self, node_id):
        return self.nodes_data.get(node_id)

    def get_edges_count(self):
        return sum(len(edges) for edges in self.adjacency_list.values())

    def __repr__(self):
        return f"TransportationGraph(nodes={len(self.adjacency_list)}, edges={self.get_edges_count()})"
