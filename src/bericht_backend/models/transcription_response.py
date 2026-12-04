from pydantic import BaseModel


class TranscriptionResponse(BaseModel):
    """The transcript of an audio recording."""

    text: str
