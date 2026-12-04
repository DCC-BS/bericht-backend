"""``POST /stt`` — transcribes a recorded complaint."""

from typing import Annotated

from dcc_backend_common.fastapi_error_handling import ApiErrorCodes, api_error_exception
from dcc_backend_common.logger import get_logger
from dcc_backend_common.usage_tracking import UsageTrackingService
from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Header, UploadFile, status

from bericht_backend.container import Container
from bericht_backend.models.transcription_response import TranscriptionResponse
from bericht_backend.services.whisper_service import WhisperService
from bericht_backend.utils.app_config import AppConfig

logger = get_logger(__name__)


@inject
def create_router(
    whisper_service: WhisperService = Provide[Container.whisper_service],
    usage_tracking_service: UsageTrackingService = Provide[Container.usage_tracking_service],
    app_config: AppConfig = Provide[Container.app_config],
) -> APIRouter:
    """Create the router for the speech-to-text endpoint."""
    logger.debug("Creating router for stt endpoint")
    router = APIRouter(tags=["speech-to-text"])

    @router.post("/stt")
    async def stt(
        audio_file: UploadFile,
        x_client_id: Annotated[str | None, Header()] = None,
    ) -> TranscriptionResponse:
        """Transcribe the uploaded audio recording."""
        if not audio_file.content_type or not audio_file.content_type.startswith(("audio/", "video/")):
            raise api_error_exception(
                errorId=ApiErrorCodes.INVALID_REQUEST,
                status=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                debugMessage=f"Unsupported content type: {audio_file.content_type}",
            )

        if audio_file.size is not None and audio_file.size > app_config.max_upload_bytes:
            raise api_error_exception(
                errorId=ApiErrorCodes.INVALID_REQUEST,
                status=status.HTTP_413_CONTENT_TOO_LARGE,
                debugMessage=f"Audio file exceeds {app_config.max_upload_size_mb} MB",
            )

        usage_tracking_service.log_event(
            "stt.transcribe",
            x_client_id,
            file_size=audio_file.size,
            content_type=audio_file.content_type,
        )

        audio_data = await audio_file.read()
        return await whisper_service.transcribe(
            audio_data,
            filename=audio_file.filename or "audio.wav",
            content_type=audio_file.content_type,
        )

    return router
