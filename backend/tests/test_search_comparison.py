import sys

sys.path.insert(0, "backend")

from app.graph.builder import build_transportation_graph
from app.algorithms.astar import astar_search
from app.algorithms.ucs import ucs_search
from app.algorithms.greedy import greedy_search


def main():

    graph = build_transportation_graph()

    start = None
    goal = None

    for node in graph.get_nodes():
        neighbors = graph.get_neighbors(node)

        if neighbors:
            start = node
            goal = neighbors[0]["to_node"]
            break

    if start is None:
        print("No connections available.")
        return

    algorithms = [
        astar_search,
        ucs_search,
        greedy_search
    ]

    print("Wasalni AI - Search Comparison")
    print("Start:", start)
    print("Goal:", goal)
    print("-" * 45)

    for algorithm in algorithms:

        result = algorithm(graph, start, goal)

        if result:
            print("\nAlgorithm:", result["algorithm"])
            print("Path:", result["path"])
            print("Total Cost:", result["total_cost"])
            print("Expanded Nodes:", result["expanded_nodes"])
        else:
            print("\nAlgorithm:", algorithm.__name__)
            print("No route found.")


if __name__ == "__main__":
    main()