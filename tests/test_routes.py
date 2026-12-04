"""Unit tests for the API routes.

The routers are built with injected mocks (no DI container, no LLM, Whisper or SMTP
server) and driven through a FastAPI TestClient.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from dcc_backend_common.fastapi_error_handling import inject_api_error_handler
from fastapi import FastAPI
from fastapi.testclient import TestClient

from bericht_backend.models.transcription_response import TranscriptionResponse
from bericht_backend.routes import mail_route, stt_route, title_route
from bericht_backend.utils.app_config import AppConfig


@pytest.fixture
def app_config() -> AppConfig:
    return AppConfig.from_env()


def _client(router) -> TestClient:
    app = FastAPI()
    inject_api_error_handler(app)
    app.include_router(router)
    return TestClient(app)


def test_stt_transcribes_audio(app_config: AppConfig):
    whisper_service = MagicMock()
    whisper_service.transcribe = AsyncMock(return_value=TranscriptionResponse(text="Hallo Welt"))
    client = _client(
        stt_route.create_router(
            whisper_service=whisper_service, usage_tracking_service=MagicMock(), app_config=app_config
        )
    )

    resp = client.post("/stt", files={"audio_file": ("rec.webm", b"audio", "audio/webm")})

    assert resp.status_code == 200
    assert resp.json() == {"text": "Hallo Welt"}
    whisper_service.transcribe.assert_awaited_once_with(b"audio", filename="rec.webm", content_type="audio/webm")


def test_stt_rejects_non_audio(app_config: AppConfig):
    whisper_service = MagicMock()
    whisper_service.transcribe = AsyncMock()
    client = _client(
        stt_route.create_router(
            whisper_service=whisper_service, usage_tracking_service=MagicMock(), app_config=app_config
        )
    )

    resp = client.post("/stt", files={"audio_file": ("note.txt", b"hello", "text/plain")})

    assert resp.status_code == 415
    whisper_service.transcribe.assert_not_awaited()


def test_title_returns_generated_title():
    title_agent = MagicMock()
    title_agent.run = AsyncMock(return_value="Defekte Strassenlampe")
    client = _client(title_route.create_router(title_agent=title_agent, usage_tracking_service=MagicMock()))

    resp = client.post("/title", json={"text": "  Die Lampe an der Ecke ist kaputt.  "})

    assert resp.status_code == 200
    assert resp.json() == {"title": "Defekte Strassenlampe"}
    title_agent.run.assert_awaited_once_with("Die Lampe an der Ecke ist kaputt.")


def test_title_rejects_empty_text():
    title_agent = MagicMock()
    title_agent.run = AsyncMock()
    client = _client(title_route.create_router(title_agent=title_agent, usage_tracking_service=MagicMock()))

    resp = client.post("/title", json={"text": "   "})

    assert resp.status_code == 400
    title_agent.run.assert_not_awaited()


def test_send_uses_file_name_form_field(app_config: AppConfig):
    mail_service = MagicMock()
    mail_service.send_email = AsyncMock(return_value=True)
    client = _client(
        mail_route.create_router(mail_service=mail_service, usage_tracking_service=MagicMock(), app_config=app_config)
    )

    resp = client.post(
        "/send",
        data={"to_email": "a@b.ch", "subject": "Bericht", "email_body": "Anbei", "file_name": "Bericht.docx"},
        files={"file": ("report.docx", b"docx", "application/octet-stream")},
    )

    assert resp.status_code == 200
    assert mail_service.send_email.await_args.kwargs["word_filename"] == "Bericht.docx"


def test_send_reports_failure(app_config: AppConfig):
    mail_service = MagicMock()
    mail_service.send_email = AsyncMock(return_value=False)
    client = _client(
        mail_route.create_router(mail_service=mail_service, usage_tracking_service=MagicMock(), app_config=app_config)
    )

    resp = client.post(
        "/send",
        data={"to_email": "a@b.ch", "subject": "Bericht", "email_body": "Anbei"},
        files={"file": ("report.docx", b"docx", "application/octet-stream")},
    )

    assert resp.status_code == 502
