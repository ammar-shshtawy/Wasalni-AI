"""Search instrumentation service. It observes existing algorithms without changing their decisions."""
from time import perf_counter

from app.algorithms.astar import astar_search
from app.algorithms.greedy import greedy_search
from app.algorithms.ucs import ucs_search
from app.graph.builder import build_transportation_graph
from app.routing.cost import journey_metrics
from app.routing.planner import plan_route
from app.services.route_service import decorate


class SearchTraceRecorder:
    """Bounded trace buffer; counters remain accurate when the payload is truncated."""
    def __init__(self, max_events=5000):
        self.max_events = max_events
        self.events = []
        self.total_events = 0
        self.event_counts = {}

    def append(self, event):
        self.total_events += 1
        event_name = event.get('event', 'unknown')
        self.event_counts[event_name] = self.event_counts.get(event_name, 0) + 1
        if event_name == 'neighbor_considered' and event.get('accepted') is True:
            self.event_counts['accepted_neighbor'] = self.event_counts.get('accepted_neighbor', 0) + 1
        if len(self.events) < self.max_events:
            self.events.append(event)

    @property
    def truncated(self):
        return self.total_events > len(self.events)


def visualize_search(start, goal, objective='fastest', weights=None, budget=None,
                     algorithm='state_aware_astar', max_trace_events=5000):
    graph_started = perf_counter()
    graph = build_transportation_graph()
    graph_build_ms = (perf_counter() - graph_started) * 1000
    trace = SearchTraceRecorder(max_trace_events)

    if algorithm == 'state_aware_astar':
        search_started = perf_counter()
        raw = plan_route(graph, start, goal, objective, weights, budget, trace=trace)
        search_ms = (perf_counter() - search_started) * 1000
        route = decorate(graph, raw, objective, budget)
        metric_source = raw
    else:
        if objective != 'fastest' or weights is not None or budget is not None:
            raise ValueError(
                'A*, UCS and Greedy comparison traces support fastest/time-only search. '
                'Use state_aware_astar for fare, budget, balanced or custom preferences.'
            )
        algorithms = {'astar': astar_search, 'ucs': ucs_search, 'greedy': greedy_search}
        fn = algorithms[algorithm]
        search_started = perf_counter()
        raw = fn(graph, start, goal, trace=trace)
        search_ms = (perf_counter() - search_started) * 1000
        if raw is None:
            route = None
            metric_source = None
        else:
            metrics = journey_metrics(raw['segments'], graph.nodes_data)
            metric_source = {**raw, **metrics}
            route = decorate(graph, metric_source, 'fastest')

    events = trace.events
    expanded_events = trace.event_counts.get('expand', 0)
    generated_events = trace.event_counts.get('enqueue', 0)
    # Legacy algorithms expose accepted discoveries as neighbor_considered events.
    if algorithm != 'state_aware_astar':
        generated_events = sum(1 for event in events if event.get('event') == 'neighbor_considered' and event.get('accepted') is True)
        # When the response is truncated, use the recorder's event stream counters
        # for the accepted-neighbor count as well (see append() normalization below).
        generated_events = trace.event_counts.get('accepted_neighbor', generated_events)
    if metric_source is None:
        final_stats = {
            'expanded_states': expanded_events,
            'generated_states': generated_events,
            'search_time_ms': round(search_ms, 3),
            'graph_build_time_ms': round(graph_build_ms, 3),
            'total_time': None,
            'fare': None,
            'transfers': None,
            'path_cost': None,
        }
    else:
        final_stats = {
            'expanded_states': metric_source.get('expanded_nodes', expanded_events),
            'generated_states': generated_events,
            'search_time_ms': round(search_ms, 3),
            'graph_build_time_ms': round(graph_build_ms, 3),
            'total_time': metric_source.get('total_time', metric_source.get('total_cost')),
            'fare': metric_source.get('fare'),
            'transfers': metric_source.get('transfers'),
            'path_cost': metric_source.get('generalized_cost', metric_source.get('total_cost')),
        }

    return {
        'algorithm': algorithm,
        'request': {
            'start': start,
            'goal': goal,
            'objective': objective,
            'weights': weights,
            'budget': budget,
        },
        'found': route is not None,
        'route': route,
        'statistics': final_stats,
        'trace': events,
        'trace_metadata': {
            'returned_events': len(events),
            'total_events': trace.total_events,
            'truncated': trace.truncated,
            'max_events': max_trace_events,
            'g_h_f_note': (
                'State-aware A*: G is accumulated weighted cost, H is the existing weighted '
                'reverse-time lower bound, F is the queue priority. A*: G is elapsed cost, '
                'H is the existing geographic-time heuristic, F=G+H. UCS: H=0 and F=G. '
                'Greedy does not calculate G or F; these values are null.'
            ),
        },
    }
