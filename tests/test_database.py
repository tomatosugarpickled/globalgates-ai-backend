import os
import unittest
from unittest.mock import patch


from database import build_database_url


class DatabaseConfigTest(unittest.TestCase):
    def test_build_database_url_uses_database_url_first(self):
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://test-url"}, clear=False):
            self.assertEqual(build_database_url(), "postgresql://test-url")

    def test_build_database_url_builds_from_parts(self):
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "",
                "DB_USER": "user",
                "DB_PASSWORD": "pass",
                "DB_HOST": "localhost",
                "DB_PORT": "5432",
                "DB_NAME": "globalgates",
            },
            clear=False,
        ):
            self.assertEqual(
                build_database_url(),
                "postgresql://user:pass@localhost:5432/globalgates",
            )
