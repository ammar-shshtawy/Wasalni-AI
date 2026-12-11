from app.routing.planner import plan_route

def budget_route(graph,start,goal,budget,**kwargs):
    result=plan_route(graph,start,goal,budget=budget)
    if result: result.update(budget=budget,remaining_budget=round(budget-result['fare'],2))
    return result
