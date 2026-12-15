"""Postgres connection and migrations. DATABASE_URL comes from the environment."""
import os
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql:///qwell_ops")


@contextmanager
def conn():
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as c:
        yield c


def migrate():
    sql = (Path(__file__).parent / "schema.sql").read_text()
    with conn() as c:
        c.execute(sql)


def audit(c, actor, action, **detail):
    c.execute("INSERT INTO audit_log (actor, action, detail) VALUES (%s, %s, %s)",
              (actor, action, psycopg.types.json.Jsonb(detail)))
