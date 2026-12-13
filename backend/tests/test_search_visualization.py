from fastapi.testclient import TestClient

from app.main import app
from app.graph.builder import build_transportation_graph
from app.routing.planner import plan_route
from app.algorithms.astar import astar_search
from app.algorithms.ucs import ucs_search
from app.algorithms.greedy import greedy_search


def test_state_aware_trace_does_not_change_route():
    graph = build_transportation_graph()
    for objective in ('fastest', 'cheapest', 'balanced', 'minimum_transfers'):
        original = plan_route(graph, 1, 302, objective)
        trace = []
        observed = plan_route(graph, 1, 302, objective, trace=trace)
        assert observed['path'] == original['path']
        assert observed['generalized_cost'] == original['generalized_cost']
        assert observed['total_time'] == original['total_time']
        assert observed['fare'] == original['fare']
        assert trace
        assert any(item['event'] == 'expand' for item in trace)
        assert any(item['event'] == 'goal_reached' for item in trace)


def test_legacy_algorithm_traces_do_not_change_results():
    graph = build_transportation_graph()
    for algorithm in (astar_search, ucs_search, greedy_search):
        original = algorithm(graph, 1, 302)
        trace = []
        observed = algorithm(graph, 1, 302, trace=trace)
        assert observed['path'] == original['path']
        assert observed['total_cost'] == original['total_cost']
        assert observed['expanded_nodes'] == original['expanded_nodes']
        assert trace


def test_visualization_endpoint_returns_structured_trace():
    client = TestClient(app)
    response = client.post('/api/routes/visualize', json={
        'start': 1, 'goal': 302, 'algorithm': 'state_aware_astar',
        'objective': 'fastest', 'max_trace_events': 100,
    })
    assert response.status_code == 200, response.text
    body = response.json()
    assert body['found'] is True
    assert body['route']['path']
    assert body['statistics']['expanded_states'] >= 0
    assert body['statistics']['search_time_ms'] >= 0
    assert body['trace']
    assert body['trace_metadata']['total_events'] >= len(body['trace'])
    assert any(event['event'] == 'goal_reached' for event in body['trace'])


def test_visualization_supports_existing_search_algorithms():
    client = TestClient(app)
    for algorithm in ('astar', 'ucs', 'greedy'):
        response = client.post('/api/routes/visualize', json={
            'start': 1, 'goal': 302, 'algorithm': algorithm,
        })
        assert response.status_code == 200, response.text
        body = response.json()
        assert body['found'] is True
        assert body['trace']
        if algorithm == 'greedy':
            # Greedy is best-first by H only; G/F are genuinely unavailable.
            expansions = [e for e in body['trace'] if e['event'] == 'expand']
            assert expansions and expansions[0]['g'] is None and expansions[0]['f'] is None


def test_visualization_rejects_unsupported_legacy_preferences():
    client = TestClient(app)
    response = client.post('/api/routes/visualize', json={
        'start': 1, 'goal': 302, 'algorithm': 'greedy', 'objective': 'cheapest',
    })
    assert response.status_code == 400


def test_existing_search_endpoint_remains_available():
    client = TestClient(app)
    response = client.post('/api/routes/search', json={'start': 1, 'goal': 302})
    assert response.status_code == 200
    assert response.json()['path']


def test_visualization_reports_no_path_without_fabricating_route(monkeypatch):
    from app.graph.transportation_graph import TransportationGraph
    import app.services.search_visualization_service as service

    graph = TransportationGraph()
    graph.add_node(1, name='Start')
    graph.add_node(2, name='Disconnected goal')
    monkeypatch.setattr(service, 'build_transportation_graph', lambda: graph)
    result = service.visualize_search(1, 2, algorithm='state_aware_astar')
    assert result['found'] is False
    assert result['route'] is None
    assert any(event['event'] == 'unreachable' for event in result['trace'])


def test_trace_limit_is_bounded_and_reported():
    client = TestClient(app)
    response = client.post('/api/routes/visualize', json={
        'start': 1, 'goal': 302, 'algorithm': 'state_aware_astar',
        'max_trace_events': 1,
    })
    assert response.status_code == 200
    body = response.json()
    assert len(body['trace']) <= 1
    assert body['trace_metadata']['truncated'] is True
    assert body['trace_metadata']['total_events'] > body['trace_metadata']['returned_events']
