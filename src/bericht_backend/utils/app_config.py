"""Application configuration loaded from the environment (validated by varlock)."""

import os
from typing import override

from dcc_backend_common.config import get_env_or_throw, log_secret
from dcc_backend_common.config.app_config import LlmConfig
from pydantic import Field

_DEFAULT_MAX_UPLOAD_SIZE_MB = 50.0
_DEFAULT_SMTP_PORT = 25


class AppConfig(LlmConfig):
    """Application configuration, extending the shared LLM config with service settings."""

    client_url: str = Field(description="The URL for the client application (CORS origin)")
    hmac_secret: str = Field(description="Secret used to pseudonymize client ids in the usage logs")
    llm_health_check_url: str = Field(description="The URL for the LLM API health check endpoint")
    whisper_url: str = Field(description="The URL for the Whisper API")
    whisper_health_check_url: str = Field(description="The URL for the Whisper API health check endpoint")
    max_upload_size_mb: float = Field(
        default=_DEFAULT_MAX_UPLOAD_SIZE_MB,
        gt=0,
        description="Maximum accepted audio upload size in MB",
    )
    smtp_host: str = Field(description="SMTP server used to send the report emails")
    smtp_port: int = Field(default=_DEFAULT_SMTP_PORT, gt=0, description="Port of the SMTP server")
    mail_from: str = Field(description="Sender address of the report emails")

    @property
    def max_upload_bytes(self) -> int:
        """The maximum upload size in bytes."""
        return int(self.max_upload_size_mb * 1024 * 1024)

    @classmethod
    @override
    def from_env(cls) -> AppConfig:
        """Build the config from the environment, raising on missing required vars."""
        return cls(
            llm_url=get_env_or_throw("LLM_URL"),
            llm_health_check_url=get_env_or_throw("LLM_HEALTH_CHECK_URL"),
            llm_api_key=get_env_or_throw("LLM_API_KEY"),
            llm_model=get_env_or_throw("LLM_MODEL"),
            client_url=get_env_or_throw("CLIENT_URL"),
            hmac_secret=get_env_or_throw("HMAC_SECRET"),
            whisper_url=get_env_or_throw("WHISPER_URL"),
            whisper_health_check_url=get_env_or_throw("WHISPER_HEALTH_CHECK_URL"),
            max_upload_size_mb=float(os.getenv("MAX_UPLOAD_SIZE_MB", str(_DEFAULT_MAX_UPLOAD_SIZE_MB))),
            smtp_host=get_env_or_throw("SMTP_HOST"),
            smtp_port=int(os.getenv("SMTP_PORT", str(_DEFAULT_SMTP_PORT))),
            mail_from=get_env_or_throw("MAIL_FROM"),
        )

    @override
    def __str__(self) -> str:
        return f"""
        AppConfig(
            client_url={self.client_url},
            llm_url={self.llm_url},
            llm_health_check_url={self.llm_health_check_url},
            llm_api_key={log_secret(self.llm_api_key)},
            llm_model={self.llm_model},
            hmac_secret={log_secret(self.hmac_secret)},
            whisper_url={self.whisper_url},
            whisper_health_check_url={self.whisper_health_check_url},
            max_upload_size_mb={self.max_upload_size_mb},
            smtp_host={self.smtp_host},
            smtp_port={self.smtp_port},
            mail_from={self.mail_from},
        )
        """
