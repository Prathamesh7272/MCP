"""LLM integration module"""

from typing import Optional

from langchain_openai import ChatOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.utils.config import get_settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class LLMservice:
    """Service for LLM interactions."""

    def __init__(self):
        """Initialize LLM service."""
        self.settings = get_settings()

        if self.settings.use_azure:
            self.client = ChatOpenAI(
                azure_endpoint=self.settings.azure_openai_endpoint,
                azure_deployment=self.settings.azure_openai_deployment_name,
                api_version=self.settings.azure_openai_api_version,
                api_key=self.settings.azure_openai_api_key,
                temperature=0.1,
            )
            logger.info(
                f"Initialized Azure LLM service with deployment: "
                f"{self.settings.azure_openai_deployment_name}"
            )
        else:
            self.llm = ChatOpenAI(
                model=self.settings.openai_llm_model,
                openai_api_key=self.settings.openai_api_key,
                temperature=0.1,
            )
            logger.info(f"Initialized OpenAI LLM service with model: {self.settings.openai_llm_model}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def generate(self, prompt: str) -> str:
        """
        Generate response from LLM.

        Args:
            prompt: Input prompt for LLM

        Returns:
            str: Generated response

        Raises:
            Exception: If generation fails
        """
        try:
            response = await self.llm.ainvoke(prompt)
            logger.debug(f"Generated response of length: {len(response.content)}")
            return response.content
        except Exception as e:
            logger.error(f"Failed to generate response: {e}")
            raise

    async def generate_structured(
        self,
        prompt: str,
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Generate structured response from LLM. (e.g , JSON)

        Args:
            prompt: Input prompt for LLM
            system_prompt: Optional system message

        Returns:
            str: Generated structured response
        """
        from langchain_core.message import HumanMessage, SystemMessage

        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        try:
            response = await self.llm.ainvoke(messages)
            return response.content
        except Exception as e:
            logger.error(f"Failed to generate structured response: {e}")
            raise


# Global LLM service instance
_llm_service: Optional[LLMservice] = None


def get_llm_service() -> LLMservice:
    """
    Get global LLM service instance.
    
    Returns:
        LLMservice: The LLM service instance
    """
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMservice()
    return _llm_service