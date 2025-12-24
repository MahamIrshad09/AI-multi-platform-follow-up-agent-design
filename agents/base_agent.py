"""Base agent class for all AI agents."""
import json
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Abstract base class for all agents in the follow-up system."""
    
    def __init__(self, llm_client):
        """
        Initialize the agent.
        
        Args:
            llm_client: LLM client instance for making API calls
        """
        self.llm = llm_client
        self.name = self.__class__.__name__
    
    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        pass
    
    @abstractmethod
    def build_user_prompt(self, context: Dict[str, Any]) -> str:
        """
        Build the user prompt from the provided context.
        
        Args:
            context: Dictionary containing relevant context for the prompt
            
        Returns:
            Formatted user prompt string
        """
        pass
    
    async def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the agent and return structured response.
        
        Args:
            context: Dictionary containing relevant context
            
        Returns:
            Parsed JSON response from the LLM
        """
        user_prompt = self.build_user_prompt(context)
        
        logger.info(f"[{self.name}] Running agent...")
        logger.debug(f"[{self.name}] User prompt: {user_prompt[:200]}...")
        
        try:
            response = await self.llm.complete(
                system_prompt=self.system_prompt,
                user_prompt=user_prompt,
                response_format="json"
            )
            
            result = json.loads(response)
            result["_agent"] = self.name
            result["_success"] = True
            
            logger.info(f"[{self.name}] Successfully processed response")
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"[{self.name}] Failed to parse JSON response: {e}")
            return {
                "_agent": self.name,
                "_success": False,
                "_error": "Failed to parse JSON response",
                "_raw_response": response if 'response' in locals() else None
            }
        except Exception as e:
            logger.error(f"[{self.name}] Error during execution: {e}")
            return {
                "_agent": self.name,
                "_success": False,
                "_error": str(e)
            }
    
    def validate_context(self, context: Dict[str, Any], required_keys: list) -> bool:
        """
        Validate that required keys exist in context.
        
        Args:
            context: Context dictionary to validate
            required_keys: List of required key names
            
        Returns:
            True if all required keys present, False otherwise
        """
        missing = [key for key in required_keys if key not in context]
        if missing:
            logger.warning(f"[{self.name}] Missing required context keys: {missing}")
            return False
        return True

