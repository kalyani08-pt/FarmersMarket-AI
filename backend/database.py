
import os

from pathlib import Path
from contextlib import contextmanager

from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool


# LOAD ENVIRONMENT CONFIGURATION

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not configured.")


# DATABASE CONNECTION POOL

pool = ConnectionPool(

    conninfo=DATABASE_URL,

    min_size=1,

    max_size=4,

    timeout=20,

    max_idle=300,

    kwargs={
        "row_factory": dict_row,
        "connect_timeout": 15,
        "prepare_threshold": None
    },

    open=False

)


# INITIALIZE CONNECTION POOL

def init_pool():

    if pool.closed:

        pool.open(wait=True, timeout=30)


# DATABASE TRANSACTION CONTEXT

@contextmanager
def get_db_connection():

    if pool.closed:

        init_pool()

    with pool.connection() as conn:

        yield conn


# DATABASE HEALTH CHECK

def check_database():

    with get_db_connection() as conn:

        result = conn.execute(
            "SELECT 1 AS connected"
        ).fetchone()

        return result["connected"] == 1


# CLOSE DATABASE CONNECTION POOL

def close_pool():

    pool.close()
