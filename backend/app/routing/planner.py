"""Goal-directed state-aware search with bounded multi-criteria labels."""
import heapq
import itertools
import math
from app.routing.fare import _road_rate, _edge_kind, _metro_fare
from app.routing.cost import journey_metrics


def plan_route(graph, start, goal, objective='fastest', weights=None, budget=None, excluded=(), trace=None):
    def record(event, **data):
        if trace is not None:
            trace.append({'event': event, 'objective': objective, **data})
    if start not in graph.nodes_data or goal not in graph.nodes_data:
        raise ValueError('Unknown station')
    defaults = {'fastest': (1,0,0), 'cheapest': (0,1,0), 'balanced': (1,2,5), 'minimum_transfers': (0,0,1), 'custom': (1,2,5)}
    if objective not in defaults: raise ValueError('Unknown objective')
    w = defaults[objective]
    if weights is not None:
        if set(weights)-{'time','fare','transfers'}: raise ValueError('Unknown weight')
        w = tuple(float(weights.get(k,v)) for k,v in zip(('time','fare','transfers'),w))
    if any(not math.isfinite(v) or v<0 for v in w) or not any(w): raise ValueError('Invalid weights')
    if budget is not None:
        if not math.isfinite(budget) or budget<0: raise ValueError("Invalid budget")
        # Reuse goal-directed searches to obtain feasible candidates without an
        # unbounded resource-constrained label explosion. Always verify final fare.
        fastest=plan_route(graph,start,goal,'fastest',excluded=excluded,trace=trace)
        if fastest is None: return None
        if fastest['fare'] is not None and fastest['fare']<=budget: return fastest
        cheapest=plan_route(graph,start,goal,'cheapest',excluded=excluded,trace=trace)
        candidates=[r for r in (cheapest,) if r and r['fare'] is not None and r['fare']<=budget]
        if not candidates: return None
        for weight in (4,):
            r=plan_route(graph,start,goal,'custom',{'time':1,'fare':weight,'transfers':0},excluded=excluded,trace=trace)
            if r and r['fare'] is not None and r['fare']<=budget: candidates.append(r)
        result=min(candidates,key=lambda r:r['total_time'])
        result['generalized_cost']=result['total_time']
        return result
    # State includes boarding line, metro entry zone and current road distance.
    counter=itertools.count(); queue=[]; labels={}; expanded=0; excluded=set(excluded)
    # Reverse shortest travel times ignore boarding waits and fares: admissible lower bound.
    reverse={}
    for u, es in graph.adjacency_list.items():
        for e in es:
            if e['connection_id'] not in excluded:
                reverse.setdefault(e['to_node'], []).append((u,e['duration']))
    lower={goal:0.0}; pending=[(0.0,goal)]
    while pending:
        value,v=heapq.heappop(pending)
        if value!=lower[v]: continue
        for u,d in reverse.get(v,()):
            candidate=value+d
            if candidate<lower.get(u,math.inf):
                lower[u]=candidate; heapq.heappush(pending,(candidate,u))
    if start not in lower:
        record('unreachable', station_id=start, goal_id=goal, reason='No directed path in reverse reachability map')
        return None

    fare_cache={}
    # Load metro tariff pairs once, avoiding thousands of SQLite connections.
    if any(n.get('zone_id') for n in graph.nodes_data.values()):
        from app.core.database import get_connection
        db=get_connection()
        try:
            fare_cache={(a,b):float(v) for a,b,v in db.execute("SELECT r.origin_id,r.destination_id,MIN(f.price) FROM gtfs_fare_rules r JOIN gtfs_fares f ON f.source=r.source AND f.fare_id=r.fare_id WHERE r.source='metro' GROUP BY r.origin_id,r.destination_id") if v is not None}
        finally: db.close()
    metro_loaded=bool(fare_cache)
    # Time-only search needs only current boarding state, not fare history.
    time_only = budget is None and w[1]==0 and w[2]==0
    def metro(a,b):
        key=(a,b)
        if key not in fare_cache: fare_cache[key]=None if metro_loaded else _metro_fare(a,b)
        return fare_cache[key]
    edge_cache={}
    def push(node,line,origin,dist,paid,current,time,changes,boarded,edges,path):
        if node not in lower:
            record('candidate_rejected', station_id=node, reason='Cannot reach goal according to reverse lower-bound map')
            return
        fare=paid+current
        if budget is not None and (paid + (current if line and line[0]=="road" else 0))>budget+1e-8:
            record('candidate_rejected', station_id=node, reason='Budget bound exceeded', g=w[0]*time+w[1]*fare+w[2]*changes, budget=budget)
            return
        score=w[0]*time+w[1]*fare+w[2]*changes
        key=(node,line,origin,boarded)
        # Distance and paid fare affect the future marginal road fare.
        vector=(time,0,0,0,0) if time_only else (time if w[0] or budget is not None else 0,paid,paid+current,dist,changes if w[2] else 0)
        bucket=labels.setdefault(key,[])
        if any(all(a<=b+1e-9 for a,b in zip(old,vector)) for old,_ in bucket):
            record('candidate_rejected', station_id=node, reason='Dominated by an existing label', g=score)
            return
        bucket[:]=[(old,i) for old,i in bucket if not all(a<=b+1e-9 for a,b in zip(vector,old))]
        i=next(counter); bucket.append((vector,i))
        cap=1
        if len(bucket)>cap:
            bucket.sort(key=lambda item:(w[0]*item[0][0]+w[1]*item[0][2]+w[2]*item[0][4],item[0][0]))
            del bucket[cap:]
            if not any(j==i for _,j in bucket):
                record('candidate_rejected', station_id=node, reason='Label bucket capacity', g=score)
                return
        # An unfinished metro fare may decrease; only committed fare is a safe bound.
        bound_fare=paid if line and line[0]=='metro' and node!=goal else fare
        priority=w[0]*(time+lower[node])+w[1]*bound_fare+w[2]*changes
        heapq.heappush(queue,(priority,time+lower[node],i,time,fare,key,dist,paid,current,changes,edges,path))
        record('enqueue', station_id=node, state={'line': line, 'metro_origin_zone': origin, 'road_distance': dist, 'boarded': boarded}, g=score, h=w[0]*lower[node], f=priority, time=time, fare=fare, transfers=changes, reason='Candidate accepted by existing label rules')
    push(start,None,None,0,0,0,0,0,False,[],[start])
    while queue:
        priority,_,i,time,fare,key,dist,paid,current,changes,edges,path=heapq.heappop(queue)
        score=w[0]*time+w[1]*fare+w[2]*changes
        if not any(j==i for _,j in labels[key]): continue
        node,line,origin,boarded=key
        record('expand', step=expanded+1, station_id=node, station_name=graph.nodes_data.get(node,{}).get('name'), state={'line': line, 'metro_origin_zone': origin, 'road_distance': dist, 'boarded': boarded}, g=score, h=w[0]*lower.get(node,0.0), f=priority, time=time, fare=fare, transfers=changes, reason='Lowest-priority active state removed from priority queue')
        if node==goal:
            record('goal_reached', station_id=node, g=score, h=0.0, f=score, reason='Destination state selected from priority queue')
            metrics=journey_metrics(edges,graph.nodes_data)
            if budget is not None and (metrics['fare'] is None or metrics['fare']>budget): continue
            return {'algorithm':'State-aware A*','path':path,'segments':edges,'expanded_nodes':expanded,'generalized_cost':score,**metrics}
        expanded+=1
        if node not in edge_cache:
            unique={}
            for e in graph.get_neighbors(node):
                if e["connection_id"] in excluded: continue
                k=(e['to_node'],e['line_id'],e['mode_id'],e['distance'],e['waiting_time'])
                if k not in unique or e["duration"]+e["waiting_time"]<unique[k]["duration"]+unique[k]["waiting_time"]: unique[k]=e
            edge_cache[node]=[(e,_edge_kind(e),_road_rate(e)) for e in unique.values()]
        for e,kind,rate in edge_cache[node]:
            nxt=e['to_node']
            if e['connection_id'] in excluded or nxt in path:
                record('neighbor_skipped', from_station=node, to_station=nxt, connection_id=e.get('connection_id'), reason='Excluded connection or cycle in current path')
                continue
            new_line=(kind,e['line_id']); p=paid; c=current; d=dist; o=origin; tr=changes; b=boarded
            if kind=='walk':
                p+=c; c=d=0; o=None; new_line=None
            else:
                if new_line!=line:
                    p+=c; c=d=0; o=None; tr+=int(boarded); b=True
                if kind=='metro':
                    if o is None: o=graph.nodes_data[node].get('zone_id')
                    c=metro(o,graph.nodes_data[nxt].get('zone_id'))
                    if c is None:
                        record('neighbor_skipped', from_station=node, to_station=nxt, connection_id=e.get('connection_id'), reason='No known metro fare for this zone pair')
                        continue
                else:
                    d+=e['distance']; c=round(max(rate['minimum'],rate['base']+d*rate['per_km']),2)
            step=dict(e); step['waiting_time']=e['waiting_time'] if new_line!=line else 0
            next_time=time+step['duration']+step['waiting_time']
            next_fare=p+c
            bound_fare = p if new_line and new_line[0] == 'metro' and nxt != goal else next_fare
            candidate_priority = w[0]*(next_time+lower.get(nxt,0.0))+w[1]*bound_fare+w[2]*tr
            record('neighbor_considered', from_station=node, to_station=nxt, to_station_name=graph.nodes_data.get(nxt,{}).get('name'), connection_id=e.get('connection_id'), mode=e.get('mode_name'), line_id=e.get('line_id'), edge_time=step['duration']+step['waiting_time'], candidate_g=w[0]*next_time+w[1]*next_fare+w[2]*tr, candidate_h=w[0]*lower.get(nxt,0.0), candidate_f=candidate_priority, reason='Outgoing connection evaluated using current objective weights and existing queue-bound fare rule')
            push(nxt,new_line,o,d,p,c,next_time,tr,b,edges+[step],path+[nxt])
    return None
