from assay.core.config import Settings

URL_TAIL = "user:secret@db.internal:5432/assay"


def settings(url: str) -> Settings:
    return Settings(_env_file=None, database_url=url)


def test_plain_postgresql_url_gets_the_asyncpg_driver():
    s = settings(f"postgresql://{URL_TAIL}")

    assert str(s.database_url) == f"postgresql+asyncpg://{URL_TAIL}"
    assert s.psycopg_database_url == f"postgresql://{URL_TAIL}"


def test_short_postgres_scheme_is_accepted():
    s = settings(f"postgres://{URL_TAIL}")

    assert str(s.database_url) == f"postgresql+asyncpg://{URL_TAIL}"


def test_asyncpg_url_is_left_alone():
    s = settings(f"postgresql+asyncpg://{URL_TAIL}")

    assert str(s.database_url) == f"postgresql+asyncpg://{URL_TAIL}"
