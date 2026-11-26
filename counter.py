"""SQL query counter: counts SELECT/INSERT/UPDATE/DELETE per HTTP request."""

from contextvars import ContextVar

from sqlalchemy import event
from sqlalchemy.engine import Engine

_count: ContextVar[int] = ContextVar("sql_count", default=0)


def reset() -> None:
    _count.set(0)


def total() -> int:
    return _count.get()


@event.listens_for(Engine, "before_cursor_execute")
def _count_queries(conn, cursor, statement, parameters, context, executemany):
    stmt = statement.lstrip().lower()
    if stmt.startswith(("select", "insert", "update", "delete")):
        _count.set(_count.get() + 1)