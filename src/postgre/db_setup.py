""" db_setup.py
"""

from psycopg2 import pool
from psycopg2.extras import RealDictCursor
import os
from dotenv import load_dotenv
from contextlib import contextmanager

load_dotenv()

dsn = os.environ["POSTGRE_URL"]
sslmode = "require" if "sslmode" not in dsn else None


# get connection
conn_pool = pool.ThreadedConnectionPool(
    minconn=1,
    maxconn=2,
    dsn = dsn,
    cursor_factory=RealDictCursor,
    sslmode=sslmode
)


@contextmanager
def get_conn():
    conn = conn_pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise
    finally:
        conn_pool.putconn(conn)


# initalize db

def init_db():
  """ initalize db
      create tables and indexes for
          - messages
          - uploads
  """

  with get_conn() as conn, conn.cursor() as cur:

    cur.execute("""

        Create Table If Not Exists messages(
            id Bigserial Primary Key,
            session_id Text Not Null,
            role Text Not Null,
            message Text Not Null,
            made_at Timestamptz Not Null Default Now()
        );

        Create Index If Not Exists messages_session_id_idx On messages(session_id, id DESC);

        Create Table If Not Exists uploads(
            id Bigserial Primary Key,
            session_id Text Not Null,
            filename Text Not Null,
            kind Text Not Null Check(kind in ('document', 'checklist')),
            content_type Text Not Null,
            data Bytea Not Null,
            made_at Timestamptz Not Null Default Now()
        );

        Create Index If Not Exists uploads_session_id_idx On uploads(session_id, id DESC);
    """)

if __name__ == '__main__':
    
    init_db()
