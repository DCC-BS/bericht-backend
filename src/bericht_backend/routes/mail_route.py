"""``POST /send`` — emails the exported report."""

from typing import Annotated

from dcc_backend_common.fastapi_error_handling import ApiErrorCodes, api_error_exception
from dcc_backend_common.logger import get_logger
from dcc_backend_common.usage_tracking import UsageTrackingService
from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Form, Header, UploadFile, status

from bericht_backend.container import Container
from bericht_backend.models.send_mail_response import SendMailResponse
from bericht_backend.services.mail_service import MailService
from bericht_backend.utils.app_config import AppConfig

logger = get_logger(__name__)

DEFAULT_FILE_NAME = "document.docx"


@inject
def create_router(
    mail_service: MailService = Provide[Container.mail_service],
    usage_tracking_service: UsageTrackingService = Provide[Container.usage_tracking_service],
    app_config: AppConfig = Provide[Container.app_config],
) -> APIRouter:
    """Create the router for the send mail endpoint."""
    logger.debug("Creating router for send endpoint")
    router = APIRouter(tags=["mail"])

    @router.post("/send")
    async def send_mail(
        to_email: Annotated[str, Form()],
        subject: Annotated[str, Form()],
        email_body: Annotated[str, Form()],
        file: UploadFile,
        file_name: Annotated[str | None, Form()] = None,
        x_client_id: Annotated[str | None, Header()] = None,
    ) -> SendMailResponse:
        """Send the report as a Word attachment to the given address."""
        if file.size is not None and file.size > app_config.max_upload_bytes:
            raise api_error_exception(
                errorId=ApiErrorCodes.INVALID_REQUEST,
                status=status.HTTP_413_CONTENT_TOO_LARGE,
                debugMessage=f"Attachment exceeds {app_config.max_upload_size_mb} MB",
            )

        usage_tracking_service.log_event("report.send", x_client_id, file_size=file.size)

        word_attachment = await file.read()
        success = await mail_service.send_email(
            to_email=to_email,
            subject=subject,
            body=email_body,
            word_attachment=word_attachment,
            word_filename=file_name or file.filename or DEFAULT_FILE_NAME,
        )

        if not success:
            raise api_error_exception(
                errorId=ApiErrorCodes.SERVICE_UNAVAILABLE,
                status=status.HTTP_502_BAD_GATEWAY,
                debugMessage="Failed to send email",
            )

        return SendMailResponse(message="Email sent successfully")

    return router
