from app.graph.transportation_graph import TransportationGraph
from app.routing.planner import plan_route
from app.graph.builder import build_transportation_graph
from app.services.route_service import decorate
from app.main import app
from fastapi.testclient import TestClient

def test_objectives():
    g=TransportationGraph()
    for n in range(1,5): g.add_node(n)
    g.add_edge(1,4,1,1,1,10,2,mode_name='Microbus')
    g.add_edge(1,2,2,1,2,1,4,mode_name='Microbus')
    g.add_edge(2,4,3,1,2,1,4,mode_name='Microbus')
    assert plan_route(g,1,4)['path']==[1,4]
    assert plan_route(g,1,4,'cheapest')['path']==[1,2,4]
    assert plan_route(g,1,4,budget=7)['path']==[1,2,4]
    assert plan_route(g,1,4,budget=1) is None
    assert plan_route(g,1,4,'custom',{'time':0,'fare':1,'transfers':0})['path']==[1,2,4]

def test_real_network():
    g=build_transportation_graph()
    assert len(g.nodes_data)>=3105
    e=next(e for es in g.adjacency_list.values() for e in es if e['mode_id']==2)
    r=plan_route(g,e['from_node'],e['to_node'])
    assert r['fare'] in (8,10,15,20)
    assert decorate(g,r,'fastest')['geometry']
    assert any(e['mode_name']=='Walk' for es in g.adjacency_list.values() for e in es)

def test_api():
    c=TestClient(app)
    assert c.get('/api/stops').status_code==200
    r=c.post('/api/routes/search',json={'start':1,'goal':302})
    assert r.status_code==200,r.text
    e=r.json()['segments'][0]['connection_id']
    assert c.post('/api/routes/simulate',json={'start':1,'goal':302,'connection_id':e,'extra_delay':10}).status_code==200
    assert c.post('/api/routes/compare',json={'start':1,'goal':302}).status_code==200
