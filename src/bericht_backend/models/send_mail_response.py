from pydantic import BaseModel


class SendMailResponse(BaseModel):
    """Response of the send mail endpoint."""

    message: str
