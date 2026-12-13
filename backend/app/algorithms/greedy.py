import heapq
import itertools

from app.algorithms.astar import haversine_distance


def greedy_search(graph, start, goal, trace=None):
    """
    Greedy Best-First Search.
    Uses geographic distance as heuristic.
    """

    if start not in graph.adjacency_list:
        raise ValueError(f"Start station {start} does not exist.")

    if goal not in graph.adjacency_list:
        raise ValueError(f"Goal station {goal} does not exist.")

    if start == goal:
        if trace is not None:
            trace.append({'event':'goal_reached','station_id':goal,'g':None,'h':0.0,'f':None,'reason':'Start station is already the destination'})
        return {
            "algorithm": "Greedy",
            "path": [start],
            "segments": [],
            "total_duration": 0,
            "total_waiting_time": 0,
            "total_cost": 0,
            "expanded_nodes": 0
        }

    def heuristic(node):
        current = graph.get_node_data(node)
        destination = graph.get_node_data(goal)

        if not current or not destination:
            return 0

        coordinates = [
            current.get("latitude"),
            current.get("longitude"),
            destination.get("latitude"),
            destination.get("longitude")
        ]

        if any(value is None for value in coordinates):
            return 0

        return haversine_distance(*coordinates)

    counter = itertools.count()

    queue = [(heuristic(start), next(counter), start)]

    visited = set()
    came_from = {}
    expanded_nodes = 0

    while queue:

        _, _, current = heapq.heappop(queue)

        if current in visited:
            continue

        visited.add(current)
        if trace is not None:
            h_current = heuristic(current)
            trace.append({'event':'expand','step':expanded_nodes+1,'station_id':current,'station_name':graph.get_node_data(current).get('name'),'g':None,'h':h_current,'f':None,'reason':'Lowest geographic heuristic removed from priority queue; Greedy does not accumulate G'})

        if current == goal:
            if trace is not None:
                trace.append({'event':'goal_reached','station_id':goal,'g':None,'h':0.0,'f':None,'reason':'Destination selected by Greedy heuristic'})
            break

        expanded_nodes += 1

        for edge in graph.get_neighbors(current):

            neighbor = edge["to_node"]

            if neighbor in visited:
                continue

            if edge["duration"] < 0 or edge["waiting_time"] < 0:
                raise ValueError("Negative costs are not supported.")

            if neighbor not in came_from:
                if trace is not None:
                    trace.append({'event':'neighbor_considered','from_station':current,'to_station':neighbor,'to_station_name':graph.get_node_data(neighbor).get('name'),'connection_id':edge.get('connection_id'),'g':None,'h':heuristic(neighbor),'f':None,'accepted':True,'reason':'First discovery; Greedy uses H only and does not calculate G/F'})

                came_from[neighbor] = {
                    "previous": current,
                    "edge": edge
                }

                heapq.heappush(
                    queue,
                    (
                        heuristic(neighbor),
                        next(counter),
                        neighbor
                    )
                )

    if goal not in visited:
        return None

    path = [goal]
    segments = []
    current = goal

    while current != start:

        previous = came_from[current]

        segments.append(previous["edge"])
        current = previous["previous"]
        path.append(current)

    path.reverse()
    segments.reverse()

    total_duration = sum(e["duration"] for e in segments)
    total_waiting_time = sum(e["waiting_time"] for e in segments)

    return {
        "algorithm": "Greedy",
        "path": path,
        "segments": segments,
        "total_duration": total_duration,
        "total_waiting_time": total_waiting_time,
        "total_cost": total_duration + total_waiting_time,
        "expanded_nodes": expanded_nodes
    }