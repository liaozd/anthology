"""DATABASE_URL parsing: SQLite path handling, PostgreSQL components,
`sslmode` pass-through and connection reuse."""
from unittest import TestCase

from anthology.settings import _parse_database_url


class DatabaseUrlTests(TestCase):
    def test_sqlite_url_keeps_lock_timeout(self):
        db = _parse_database_url("sqlite:////app/data/db.sqlite3")
        self.assertEqual(db["ENGINE"], "django.db.backends.sqlite3")
        self.assertEqual(db["NAME"], "/app/data/db.sqlite3")
        self.assertEqual(db["OPTIONS"]["timeout"], 20)

    def test_postgres_url_components_and_sslmode(self):
        db = _parse_database_url(
            "postgresql://user:p%40ss@db.example.com:5433/anthology?sslmode=require"
        )
        self.assertEqual(db["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(db["NAME"], "anthology")
        self.assertEqual(db["USER"], "user")
        # Percent-encoded credentials are decoded, not passed through raw.
        self.assertEqual(db["PASSWORD"], "p@ss")
        self.assertEqual(db["HOST"], "db.example.com")
        self.assertEqual(db["PORT"], 5433)
        # The query string goes to libpq instead of being silently dropped.
        self.assertEqual(db["OPTIONS"], {"sslmode": "require"})
        self.assertEqual(db["CONN_MAX_AGE"], 60)

    def test_postgres_url_without_query(self):
        db = _parse_database_url("postgres://user:pass@db.example.com/anthology")
        self.assertEqual(db["OPTIONS"], {})
        self.assertEqual(db["PORT"], 5432)

    def test_unsupported_scheme_is_rejected(self):
        with self.assertRaises(ValueError):
            _parse_database_url("mysql://user:pass@db.example.com/anthology")
