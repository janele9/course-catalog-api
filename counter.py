from sqlalchemy import event
from db import engine

class QueryCounter:
    count: int = 0

counter = QueryCounter()

@event.listens_for(engine, "before_cursor_execute")
def _count_queries(conn, cursor, statement, parameters, context, executemany):
    stmt = statement.lstrip().lower()
    if stmt.startswith(("select", "insert", "update", "delete")):
        counter.count += 1