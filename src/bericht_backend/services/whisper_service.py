"""Client for the external Whisper speech-to-text API."""

import httpx
from dcc_backend_common.fastapi_error_handling import ApiErrorCodes, api_error_exception
from dcc_backend_common.logger import get_logger
from fastapi import status

from bericht_backend.models.response_format import ResponseFormat
from bericht_backend.models.transcription_response import TranscriptionResponse
from bericht_backend.utils.app_config import AppConfig

logger = get_logger(__name__)


class WhisperService:
    """Transcribes audio recordings with the Whisper API."""

    def __init__(self, app_config: AppConfig) -> None:
        self.app_config = app_config
        # Short connect, but a long read so longer recordings do not time out.
        timeout = httpx.Timeout(connect=10.0, write=60.0, read=300.0, pool=10.0)
        self.client = httpx.AsyncClient(
            timeout=timeout,
            headers={"Authorization": f"Bearer {app_config.llm_api_key}"},
        )

    async def aclose(self) -> None:
        """Close the HTTP client. Called from the FastAPI lifespan."""
        await self.client.aclose()

    async def transcribe(self, audio_data: bytes, filename: str, content_type: str) -> TranscriptionResponse:
        """Transcribe the given audio data to text.

        Args:
            audio_data: The binary audio data to transcribe.
            filename: The name of the uploaded file (used by Whisper to detect the format).
            content_type: The MIME type of the uploaded file.

        Raises:
            ApiErrorException: Whisper is unreachable, timed out, or answered with an error.
        """
        url = f"{self.app_config.whisper_url}/audio/transcriptions"
        data = {
            "response_format": ResponseFormat.JSON.value,
            # Speaker labels are meaningless for a single dictation and diarization
            # needs the gated pyannote model.
            "diarization": "false",
        }
        files = {"file": (filename, audio_data, content_type)}

        try:
            response = await self.client.post(url, data=data, files=files)
        except httpx.TimeoutException as e:
            logger.exception("Whisper request timed out")
            raise api_error_exception(
                errorId=ApiErrorCodes.SERVICE_UNAVAILABLE,
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
                debugMessage="Whisper request timed out",
            ) from e
        except httpx.TransportError as e:
            logger.exception("Whisper request failed")
            raise api_error_exception(
                errorId=ApiErrorCodes.SERVICE_UNAVAILABLE,
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
                debugMessage=f"Whisper request failed: {type(e).__name__}",
            ) from e

        if response.is_error:
            logger.error(
                "Whisper returned an error",
                status_code=response.status_code,
                body=response.text[:1000],
            )
            raise api_error_exception(
                errorId=ApiErrorCodes.SERVICE_UNAVAILABLE,
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
                debugMessage=f"Whisper returned HTTP {response.status_code}",
            )

        transcription = TranscriptionResponse.model_validate(response.json())
        transcription.text = transcription.text.replace("ß", "ss").strip()
        return transcription
