"""``POST /title`` — generates a title for a complaint text."""

from typing import Annotated

from dcc_backend_common.fastapi_error_handling import ApiErrorCodes, api_error_exception
from dcc_backend_common.logger import get_logger
from dcc_backend_common.usage_tracking import UsageTrackingService
from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Header, status

from bericht_backend.agents.title_agent import TitleAgent
from bericht_backend.container import Container
from bericht_backend.models.generate_title_input import GenerateTitleInput
from bericht_backend.models.generate_title_response import GenerateTitleResponse

logger = get_logger(__name__)

# Rough upper bound so a single request cannot exceed the model context.
MAX_TEXT_LENGTH = 32_000


@inject
def create_router(
    title_agent: TitleAgent = Provide[Container.title_agent],
    usage_tracking_service: UsageTrackingService = Provide[Container.usage_tracking_service],
) -> APIRouter:
    """Create the router for the title generation endpoint."""
    logger.debug("Creating router for title endpoint")
    router = APIRouter(tags=["title"])

    @router.post("/title")
    async def generate_title(
        request: GenerateTitleInput,
        x_client_id: Annotated[str | None, Header()] = None,
    ) -> GenerateTitleResponse:
        """Generate a concise title for the given text."""
        text = request.text.strip()
        if not text:
            raise api_error_exception(
                errorId=ApiErrorCodes.INVALID_REQUEST,
                status=status.HTTP_400_BAD_REQUEST,
                debugMessage="Text cannot be empty",
            )
        if len(text) > MAX_TEXT_LENGTH:
            raise api_error_exception(
                errorId=ApiErrorCodes.INVALID_REQUEST,
                status=status.HTTP_400_BAD_REQUEST,
                debugMessage=f"Text is too long. Maximum length is {MAX_TEXT_LENGTH} characters.",
            )

        usage_tracking_service.log_event("title.generate", x_client_id, text_length=len(text))

        try:
            title = await title_agent.run(text)
        except Exception as e:
            logger.exception("Failed to generate title", text_length=len(text))
            raise api_error_exception(
                errorId=ApiErrorCodes.UNEXPECTED_ERROR,
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                debugMessage="Failed to generate title",
            ) from e

        return GenerateTitleResponse(title=title)

    return router
