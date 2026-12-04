"""Shared test configuration.

Importing the routes pulls in the DI container, which builds ``AppConfig.from_env()`` at
import time. Provide dummy values so unit tests can import the app without a real
environment. ``setdefault`` means a real environment still takes precedence.
"""

import os

_DUMMY_ENV = {
    "IS_PROD": "false",
    "LLM_URL": "http://llm.test/v1",
    "LLM_HEALTH_CHECK_URL": "http://llm.test/health",
    "LLM_API_KEY": "test-key",
    "LLM_MODEL": "test-model",
    "CLIENT_URL": "http://client.test",
    "HMAC_SECRET": "test-secret",
    "WHISPER_URL": "http://whisper.test/v1",
    "WHISPER_HEALTH_CHECK_URL": "http://whisper.test/readyz",
    "SMTP_HOST": "smtp.test",
    "SMTP_PORT": "25",
    "MAIL_FROM": "noreply@test.ch",
}

for _key, _value in _DUMMY_ENV.items():
    os.environ.setdefault(_key, _value)
