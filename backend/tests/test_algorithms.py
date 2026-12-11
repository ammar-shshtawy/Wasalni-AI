import pytest
from app.graph.transportation_graph import TransportationGraph
from app.algorithms.astar import astar_search
from app.algorithms.ucs import ucs_search
from app.algorithms.greedy import greedy_search

@pytest.mark.parametrize('search', [astar_search, ucs_search, greedy_search])
def test_simple_path(search):
    graph = TransportationGraph()
    for node in range(1, 4):
        graph.add_node(node, latitude=30, longitude=31)
    graph.add_edge(1, 2, 1, 1, 1, 1, 5, waiting_time=2)
    result = search(graph, 1, 2)
    assert result['path'] == [1, 2]
    assert result['total_cost'] == 7
    assert search(graph, 1, 3) is None
    assert search(graph, 1, 1)['total_cost'] == 0
