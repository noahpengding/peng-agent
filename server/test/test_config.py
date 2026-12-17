import unittest
lazy import os
lazy import runpy
lazy from pathlib import Path
lazy from unittest.mock import patch


class TestConfig(unittest.TestCase):
    def setUp(self):
        required_env = {
            "APP_NAME": "TestApp",
            "ENV": "test",
            "LOG_LEVEL": "DEBUG",
            "HOST": "0.0.0.0",
            "PORT": "8000",
            "S3_URL": "http://minio:9000",
            "S3_BUCKET": "test",
            "S3_ACCESS_KEY": "access",
            "S3_SECRET_KEY": "secret",
            "S3_BASE_PATH": "base",
            "S3_REGION": "us-east-1",
            "QDRANT_HOST": "qdrant",
            "QDRANT_PORT": "6333",
            "DEFAULT_OPERATOR": "op",
            "DEFAULT_BASE_MODEL": "model",
            "EMBEDDING_OPERATOR": "op",
            "EMBEDDING_MODEL": "emb",
            "EMBEDDING_SIZE": "1536",
            "DD_API_KEY": "key",
            "DD_SITE": "site",
            "DD_SERVICE": "svc",
            "MYSQL_HOST": "localhost",
            "MYSQL_USER": "user",
            "MYSQL_PASSWORD": "pass",
            "MYSQL_DATABASE": "db",
            "REDIS_HOST": "localhost",
            "REDIS_PORT": "6379",
            "REDIS_DB": "0",
            "REDIS_PASSWORD": "pass",
            "JWT_SECRET_KEY": "secret",
            "ADMIN_PASSWORD": "admin",
            "TAVILY_API_KEY": "key",
            "WEB_SEARCH_MAX_RESULTS": "5",
            "CRAWLER4AI_URL": "http://crawl",
            "INPUT_MAX_LENGTH": "4096",
            "OUTPUT_MAX_LENGTH": "4096",
            "SMTP_SERVER": "smtp",
            "SMTP_PORT": "587",
            "SMTP_USE_SSL": "False",
            "SMTP_USERNAME": "user",
            "SMTP_PASSWORD": "pass"
        }
        # Reloading the shared module would leak test credentials to lazy imports
        # resolved by later tests. Evaluate the config in a separate namespace.
        config_file = Path(__file__).resolve().parents[1] / "config" / "config.py"
        with patch.dict(os.environ, required_env):
            self.config = runpy.run_path(str(config_file))["config"]

    def test_config_load(self):
        self.assertEqual(self.config.app_name, "TestApp")
        self.assertEqual(self.config.log_level, "DEBUG")

    def test_config_defaults(self):
        self.assertEqual(self.config.s3_bucket, "test")
        self.assertEqual(self.config.jwt_secret_key, "secret")

if __name__ == '__main__':
    unittest.main()
