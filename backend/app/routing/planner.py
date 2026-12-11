"""State-aware uniform cost search with bounded Pareto labels for budgets."""
import heapq
import itertools
import math
from app.routing.fare import _road_rate, _edge_kind, _metro_fare
from app.routing.cost import journey_metrics


def plan_route(graph, start, goal, objective='fastest', weights=None, budget=None, excluded=()):
    if start not in graph.nodes_data or goal not in graph.nodes_data:
        raise ValueError('Unknown station')
    defaults = {'fastest': (1,0,0), 'cheapest': (0,1,0), 'balanced': (1,2,5), 'minimum_transfers': (0,0,1), 'custom': (1,2,5)}
    if objective not in defaults: raise ValueError('Unknown objective')
    w = defaults[objective]
    if weights is not None:
        if set(weights)-{'time','fare','transfers'}: raise ValueError('Unknown weight')
        w = tuple(float(weights.get(k,v)) for k,v in zip(('time','fare','transfers'),w))
    if any(not math.isfinite(v) or v<0 for v in w) or not any(w): raise ValueError('Invalid weights')
    if budget is not None: w=(1,0,0)
    # State includes boarding line, metro entry zone and current road distance.
    counter=itertools.count(); queue=[]; labels={}; expanded=0; excluded=set(excluded)
    fare_cache={}
    # Time-only search needs only current boarding state, not fare history.
    time_only = budget is None and w[1]==0 and w[2]==0
    def metro(a,b):
        key=(a,b)
        if key not in fare_cache: fare_cache[key]=_metro_fare(a,b)
        return fare_cache[key]
    def push(node,line,origin,dist,paid,current,time,changes,boarded,edges,path):
        fare=paid+current
        if budget is not None and paid>budget+1e-8: return
        score=w[0]*time+w[1]*fare+w[2]*changes
        key=(node,line,origin,boarded)
        # Distance and paid fare affect the future marginal road fare.
        vector=(time,0,0,0,0) if time_only else (time,paid,current,dist,changes)
        bucket=labels.setdefault(key,[])
        if any(all(a<=b+1e-9 for a,b in zip(old,vector)) for old,_ in bucket): return
        bucket[:]=[(old,i) for old,i in bucket if not all(a<=b+1e-9 for a,b in zip(vector,old))]
        i=next(counter); bucket.append((vector,i))
        if len(bucket)>4:
            bucket.sort(key=lambda item:(w[0]*item[0][0]+w[1]*(item[0][1]+item[0][2])+w[2]*item[0][4],item[0][0]))
            del bucket[4:]
            if not any(j==i for _,j in bucket): return
        heapq.heappush(queue,(score,time,fare,i,key,dist,paid,current,changes,edges,path))
    push(start,None,None,0,0,0,0,0,False,[],[start])
    while queue:
        score,time,fare,i,key,dist,paid,current,changes,edges,path=heapq.heappop(queue)
        if not any(j==i for _,j in labels[key]): continue
        node,line,origin,boarded=key
        if node==goal:
            metrics=journey_metrics(edges,graph.nodes_data)
            if budget is not None and (metrics['fare'] is None or metrics['fare']>budget): continue
            return {'algorithm':'Bounded state-aware UCS','path':path,'segments':edges,'expanded_nodes':expanded,'generalized_cost':score,**metrics}
        expanded+=1
        if expanded>25000: raise ValueError('Search limit reached; try closer stations')
        unique={}
        for e in graph.get_neighbors(node):
            if e["connection_id"] in excluded: continue
            k=(e["to_node"],e["line_id"],e["mode_id"])
            if k not in unique or e["duration"]+e["waiting_time"]<unique[k]["duration"]+unique[k]["waiting_time"]: unique[k]=e
        for e in unique.values():
            nxt=e['to_node']
            if e['connection_id'] in excluded or nxt in path: continue
            kind=_edge_kind(e); new_line=(kind,e['line_id']); p=paid; c=current; d=dist; o=origin; tr=changes; b=boarded
            if kind=='walk':
                p+=c; c=d=0; o=None; new_line=None
            else:
                if new_line!=line:
                    p+=c; c=d=0; o=None; tr+=int(boarded); b=True
                if kind=='metro':
                    if o is None: o=graph.nodes_data[node].get('zone_id')
                    c=metro(o,graph.nodes_data[nxt].get('zone_id'))
                    if c is None: continue
                else:
                    d+=e['distance']; rate=_road_rate(e); c=round(max(rate['minimum'],rate['base']+d*rate['per_km']),2)
            step=dict(e); step['waiting_time']=e['waiting_time'] if new_line!=line else 0
            push(nxt,new_line,o,d,p,c,time+step['duration']+step['waiting_time'],tr,b,edges+[step],path+[nxt])
    return None
