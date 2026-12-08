from procrastinate import App, PsycopgConnector

from assay.core.config import get_settings

app = App(
    connector=PsycopgConnector(conninfo=get_settings().psycopg_database_url),
    import_paths=["assay.worker.tasks"],
)
