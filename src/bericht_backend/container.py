"""Dependency injection container wiring config, agents, and services."""

from dcc_backend_common.usage_tracking import UsageTrackingService
from dependency_injector import containers, providers

from bericht_backend.agents.title_agent import TitleAgent
from bericht_backend.services.mail_service import MailService
from bericht_backend.services.whisper_service import WhisperService
from bericht_backend.utils.app_config import AppConfig


class Container(containers.DeclarativeContainer):
    """Providers for the app's config, agents, and services.

    ``AppConfig.from_env()`` runs at import time of this module, so importing it
    requires a populated environment.
    """

    app_config: providers.Object[AppConfig] = providers.Object(AppConfig.from_env())

    usage_tracking_service: providers.Singleton[UsageTrackingService] = providers.Singleton(
        UsageTrackingService,
        hmac_secret=app_config.provided.hmac_secret,
    )

    title_agent: providers.Singleton[TitleAgent] = providers.Singleton(TitleAgent, config=app_config)

    whisper_service: providers.Singleton[WhisperService] = providers.Singleton(WhisperService, app_config=app_config)

    mail_service: providers.Singleton[MailService] = providers.Singleton(MailService, app_config=app_config)
