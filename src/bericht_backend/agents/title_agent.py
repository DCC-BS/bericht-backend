"""LLM agent that generates a short title for a complaint text."""

from typing import override

from dcc_backend_common.config.app_config import LlmConfig
from dcc_backend_common.llm_agent import BaseAgent
from pydantic_ai import Agent
from pydantic_ai.models import Model

TITLE_INSTRUCTIONS = """
You are a title generation AI.
- Generate a title and only the title for the given text.
- Ensure the title is in the same language as the text.
- The title should be concise and relevant to the content of the text.
- Do not wrap the title in quotes and do not add any explanation.
"""


class TitleAgent(BaseAgent[None, str]):
    """Generates a concise title in the language of the given text.

    The base agent post-processes the output (replaces ``ß`` with ``ss`` and trims
    whitespace), so the result can be used as-is.
    """

    def __init__(self, config: LlmConfig):
        super().__init__(config, output_type=str, enable_thinking=False)

    @override
    def create_agent(self, model: Model) -> Agent[None, str]:
        return Agent(model=model, output_type=str, instructions=TITLE_INSTRUCTIONS)
