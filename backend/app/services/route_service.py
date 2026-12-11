from app.graph.builder import build_transportation_graph
from app.routing.planner import plan_route
from app.explanations.engine import explain_route
from app.algorithms.astar import astar_search
from app.algorithms.ucs import ucs_search
from app.algorithms.greedy import greedy_search
from time import perf_counter


def decorate(graph,result,objective,budget=None):
    if result is None: return None
    result['explanation']=explain_route(result,'budget' if budget is not None else objective)
    result['stops']=[graph.nodes_data[n] for n in result['path']]
    result['geometry']=[[s['latitude'],s['longitude']] for s in result['stops']]
    result['steps']=[{'from':graph.nodes_data[e['from_node']]['name'],'to':graph.nodes_data[e['to_node']]['name'],**e} for e in result['segments']]
    if budget is not None: result.update(budget=budget,remaining_budget=round(budget-result['fare'],2))
    return result


def find_route(start,goal,objective='fastest',weights=None,budget=None):
    graph=build_transportation_graph()
    return decorate(graph,plan_route(graph,start,goal,objective,weights,budget),objective,budget)


def alternatives(start,goal,objective='fastest',weights=None,budget=None):
    graph=build_transportation_graph(); results=[]; seen=set()
    for obj in dict.fromkeys([objective,'fastest','cheapest','minimum_transfers','balanced']):
        r=plan_route(graph,start,goal,obj,weights if obj==objective else None,budget)
        if r:
            key=tuple(e['connection_id'] for e in r['segments'])
            if key not in seen: results.append(decorate(graph,r,obj,budget)); seen.add(key)
    return results


def compare(start,goal):
    graph=build_transportation_graph(); results=[]
    for fn in (astar_search,ucs_search,greedy_search):
        t=perf_counter(); r=fn(graph,start,goal); elapsed=(perf_counter()-t)*1000
        results.append({'algorithm':fn.__name__,'runtime_ms':elapsed,'result':r})
    return results
