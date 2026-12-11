from app.graph.builder import build_transportation_graph
from app.routing.planner import plan_route
from app.routing.cost import journey_metrics
from app.graph.transportation_graph import TransportationGraph
import pytest

@pytest.fixture(scope='module')
def network():
    return build_transportation_graph()

@pytest.mark.parametrize('objective',['fastest','cheapest','balanced','minimum_transfers'])
def test_long_cairo_route(network,objective):
    r=plan_route(network,2714,70,objective)
    assert r and r['path'][0]==2714 and r['path'][-1]==70
    m=journey_metrics(r['segments'],network.nodes_data)
    for key in ('fare','total_time','transfers','distance'):
        assert r[key]==m[key]
    assert all(e['from_node']==a and e['to_node']==b for a,b,e in zip(r['path'],r['path'][1:],r['segments']))

def test_long_budget(network):
    r=plan_route(network,2714,70,budget=200)
    assert r and r['fare']<=200
    assert plan_route(network,2714,70,budget=1) is None

def test_disconnected_and_blocked():
    g=TransportationGraph()
    for n in range(1,4): g.add_node(n)
    g.add_edge(1,2,1,1,1,1,1,mode_name='Microbus')
    assert plan_route(g,1,3) is None
    assert plan_route(g,1,2,excluded=(1,)) is None
    assert plan_route(g,1,1)['total_time']==0
