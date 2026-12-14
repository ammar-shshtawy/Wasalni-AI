from app.core.database import get_connection
from app.graph.builder import build_transportation_graph
from app.routing.planner import plan_route


def create_disruption(connection_id, disruption_type, extra_delay=0, is_blocked=False):
    if extra_delay < 0:
        raise ValueError("extra_delay cannot be negative.")
    connection = get_connection()
    try:
        cursor = connection.cursor()
        exists = cursor.execute(
            "SELECT 1 FROM connections WHERE connection_id = ?",
            (connection_id,)
        ).fetchone()
        if not exists:
            raise ValueError(f"Connection {connection_id} does not exist.")
        cursor.execute(
            """INSERT INTO disruptions
               (connection_id, disruption_type, extra_delay, is_blocked, is_active)
               OUTPUT INSERTED.disruption_id
               VALUES (?, ?, ?, ?, 1)""",
            (connection_id, disruption_type, extra_delay, int(is_blocked))
        )
        new_id = cursor.fetchone()[0]
        connection.commit()
        return new_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def deactivate_disruption(disruption_id):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE disruptions SET is_active = 0 WHERE disruption_id = ?",
            (disruption_id,)
        )
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()


def replan_route(start, goal, objective="fastest", weights=None):
    # Rebuilding the graph reloads active disruptions and excludes blocked edges.
    graph = build_transportation_graph()
    return plan_route(graph, start, goal, objective, weights)
