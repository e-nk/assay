"""Apply Procrastinate's schema if it is missing. Safe to run on every deploy.

`procrastinate schema --apply` fails when the schema already exists, so this
checks first and only applies it on a fresh database.
"""

import subprocess
import sys

import psycopg

from assay.core.config import get_settings


def main() -> int:
    with psycopg.connect(get_settings().psycopg_database_url) as conn:
        row = conn.execute("SELECT to_regclass('public.procrastinate_jobs')").fetchone()

    if row and row[0] is not None:
        print("procrastinate schema already present")
        return 0

    print("procrastinate schema missing: applying it")
    return subprocess.call(["procrastinate", "--app=assay.worker.app.app", "schema", "--apply"])


if __name__ == "__main__":
    sys.exit(main())
