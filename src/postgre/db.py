""" db.py
"""

from psycopg2 import pool
from psycopg2.extras import RealDictCursor
import os
import threading
from dotenv import load_dotenv
from contextlib import contextmanager

load_dotenv()

dsn = os.environ["POSTGRE_URL"]
sslmode = "require" if "sslmode" not in dsn else None


conn_pool = None
pool_lock = threading.Lock()

def get_pool():
    global conn_pool
    with pool_lock:
        if conn_pool is None:
            conn_pool = pool.ThreadedConnectionPool(
                minconn=1,
                maxconn=4,
                dsn = dsn,
                cursor_factory=RealDictCursor,
                sslmode=sslmode,
                connect_timeout=10
            )
    return conn_pool


@contextmanager
def get_conn():
    conn_pool = get_pool()
    conn = conn_pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise
    finally:
        conn_pool.putconn(conn)

def add_message(
      session_id: str,
      role: str,
      message: str,
):
    """ add message to db
    """
    with get_conn() as conn, conn.cursor() as cur:

      cur.execute("""
          Insert Into messages (session_id, role, message)
          Values (%s, %s, %s)
      """, (
          session_id,
          role,
          message,
      ))


def save_upload(
    session_id: str,
    filename: str,
    kind: str,
    content_type: str,
    data: bytes,
):
  """ save upload to db
  """
  with get_conn() as conn, conn.cursor() as cur:
    cur.execute("""
        Insert Into uploads (session_id, filename, kind, content_type, data)
        Values (%s, %s, %s, %s, %s) Returning id
    """, ( session_id,
           filename,
           kind,
           content_type,
           data
    ))
    return cur.fetchone()['id']


def get_message_history(
    session_id: str,
    limit: int = 10
) -> list[dict]:
  """ gets last 10 messages from db
  """

  with get_conn() as conn, conn.cursor() as cur:
    cur.execute("""
        Select role, message
        From messages
        Where session_id = %s
        Order by id DESC
        Limit %s
    """, (session_id,
          limit
    ))

    rows = cur.fetchall()
    return list(reversed(rows))


def get_latest_upload(
    session_id: str,
    kind: str
) -> dict:
  """ gets latest upload from db
  """

  with get_conn() as conn, conn.cursor() as cur:

    cur.execute("""
        Select filename, content_type, data
        From uploads
        Where session_id = %s And kind = %s
        Order by id DESC
        Limit 1
    """, (session_id,
          kind
    ))

    return cur.fetchone()
