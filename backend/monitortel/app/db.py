from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from . import config


@contextmanager
def conn():
    with psycopg.connect(config.DB_URL, row_factory=dict_row, autocommit=True) as c:
        yield c
