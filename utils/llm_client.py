"""LLM Client wrapper supporting OpenAI and Google Gemini."""
import os
import json
import logging
import asyncio
from typing import Optional
from enum import Enum

logger = logging.getLogger(__name__)


class LLMProvider(Enum):
    """Supported LLM providers."""
    OPENAI = "openai"
    GEMINI = "gemini"


class LLMClient:
    """
    Unified LLM client supporting multiple providers.
    
    Supports:
    - OpenAI GPT models (paid)
    - Google Gemini (FREE tier available!)
    
    Auto-detects provider from environment variables.
    Prefers Gemini if GEMINI_API_KEY is set (it's free!).
    """
    
    def __init__(
        self,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None
    ):
        """
        Initialize the LLM client.
        
        Args:
            provider: "openai" or "gemini" (auto-detects from env vars if not set)
            api_key: API key (defaults to env vars)
            model: Model name (defaults based on provider)
        """
        # Auto-detect provider from available API keys
        self.provider = self._detect_provider(provider)
        
        if self.provider == LLMProvider.GEMINI:
            self._init_gemini(api_key, model)
        else:
            self._init_openai(api_key, model)
        
        logger.info(f"LLM Client initialized: {self.provider.value} / {self.model}")
    
    def _detect_provider(self, provider: Optional[str]) -> LLMProvider:
        """Auto-detect provider from env vars or explicit setting."""
        if provider:
            return LLMProvider(provider.lower())
        
        # Check for API keys - prefer Gemini if available (it's free!)
        if os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"):
            return LLMProvider.GEMINI
        elif os.getenv("OPENAI_API_KEY"):
            return LLMProvider.OPENAI
        else:
            # Default to Gemini since it has free tier
            return LLMProvider.GEMINI
    
    def _init_gemini(self, api_key: Optional[str], model: Optional[str]):
        """Initialize Google Gemini client."""
        try:
            import google.generativeai as genai
            self.genai = genai
        except ImportError:
            raise ImportError(
                "Google Generative AI package not installed.\n"
                "Install with: pip install google-generativeai"
            )
        
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        
        if not self.api_key:
            raise ValueError(
                "Gemini API key not provided.\n"
                "Set GEMINI_API_KEY environment variable.\n"
                "Get your FREE key at: https://aistudio.google.com/app/apikey"
            )
        
        genai.configure(api_key=self.api_key)
        
        # Use gemini-2.5-flash for free tier (latest & capable)
        self.model = model or os.getenv("GEMINI_MODEL", "models/gemini-2.5-flash")
        self.client = genai.GenerativeModel(self.model)
    
    def _init_openai(self, api_key: Optional[str], model: Optional[str]):
        """Initialize OpenAI client."""
        from openai import AsyncOpenAI
        
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        base_url = os.getenv("OPENAI_BASE_URL")
        
        if not self.api_key:
            raise ValueError(
                "OpenAI API key not provided.\n"
                "Set OPENAI_API_KEY environment variable.\n"
                "Or use FREE Gemini by setting GEMINI_API_KEY instead!"
            )
        
        self.model = model or os.getenv("LLM_MODEL", "gpt-4o")
        
        client_kwargs = {"api_key": self.api_key}
        if base_url:
            client_kwargs["base_url"] = base_url
        
        self.client = AsyncOpenAI(**client_kwargs)
    
    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: str = "json",
        temperature: float = 0.7,
        max_tokens: int = 4000
    ) -> str:
        """
        Make a completion request to the LLM.
        
        Args:
            system_prompt: System message defining behavior
            user_prompt: User message with the actual request
            response_format: "json" for JSON output, "text" for plain text
            temperature: Creativity setting (0.0-2.0)
            max_tokens: Maximum tokens in response
            
        Returns:
            Response content as string
        """
        if self.provider == LLMProvider.GEMINI:
            return await self._complete_gemini(
                system_prompt, user_prompt, response_format, temperature, max_tokens
            )
        else:
            return await self._complete_openai(
                system_prompt, user_prompt, response_format, temperature, max_tokens
            )
    
    async def _complete_gemini(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: str,
        temperature: float,
        max_tokens: int
    ) -> str:
        """Gemini completion."""
        # Combine prompts (Gemini uses a single prompt style)
        full_prompt = f"""SYSTEM INSTRUCTIONS:
{system_prompt}

---

USER REQUEST:
{user_prompt}"""
        
        if response_format == "json":
            full_prompt += "\n\n---\nIMPORTANT: Respond with valid JSON only. No markdown code blocks, no explanations, just the raw JSON object."
        
        generation_config = {
            "temperature": temperature,
            "max_output_tokens": max_tokens,
        }
        
        # Enable JSON mode for Gemini 1.5+
        if response_format == "json":
            generation_config["response_mime_type"] = "application/json"
        
        try:
            logger.debug(f"Making Gemini request to {self.model}...")
            
            # Run sync Gemini in executor for async compatibility
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.generate_content(
                    full_prompt,
                    generation_config=generation_config
                )
            )
            
            content = response.text
            
            # Clean up response if needed
            if response_format == "json":
                content = self._clean_json_response(content)
            
            logger.debug(f"Gemini response received ({len(content)} chars)")
            return content
            
        except Exception as e:
            logger.error(f"Gemini request failed: {e}")
            raise
    
    async def _complete_openai(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: str,
        temperature: float,
        max_tokens: int
    ) -> str:
        """OpenAI completion."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        request_kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        if response_format == "json":
            request_kwargs["response_format"] = {"type": "json_object"}
        
        try:
            logger.debug(f"Making OpenAI request to {self.model}...")
            
            response = await self.client.chat.completions.create(**request_kwargs)
            content = response.choices[0].message.content
            
            logger.debug(f"OpenAI response received ({len(content)} chars)")
            return content
            
        except Exception as e:
            logger.error(f"OpenAI request failed: {e}")
            raise
    
    def _clean_json_response(self, content: str) -> str:
        """Clean markdown code blocks from JSON response."""
        content = content.strip()
        
        # Remove markdown code blocks if present
        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]
        
        if content.endswith("```"):
            content = content[:-3]
        
        return content.strip()
    
    async def complete_with_retry(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: str = "json",
        max_retries: int = 3,
        **kwargs
    ) -> str:
        """
        Make a completion request with automatic retries.
        
        Args:
            system_prompt: System message
            user_prompt: User message
            response_format: Output format
            max_retries: Number of retry attempts
            **kwargs: Additional arguments for complete()
            
        Returns:
            Response content as string
        """
        last_error = None
        
        for attempt in range(max_retries):
            try:
                return await self.complete(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    response_format=response_format,
                    **kwargs
                )
            except Exception as e:
                last_error = e
                logger.warning(f"Attempt {attempt + 1}/{max_retries} failed: {e}")
                
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
        
        raise last_error


class MockLLMClient:
    """
    Mock LLM client for testing without API calls.
    """
    
    def __init__(self, responses: Optional[dict] = None):
        """
        Initialize mock client.
        
        Args:
            responses: Dict mapping prompt substrings to responses
        """
        self.responses = responses or {}
        self.call_log = []
        self.provider = LLMProvider.GEMINI  # Fake provider for tests
        self.model = "mock-model"
    
    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: str = "json",
        **kwargs
    ) -> str:
        """Return mock response."""
        self.call_log.append({
            "system_prompt": system_prompt,
            "user_prompt": user_prompt
        })
        
        # Check for matching response
        for key, response in self.responses.items():
            if key in user_prompt or key in system_prompt:
                return json.dumps(response) if isinstance(response, dict) else response
        
        # Default mock responses
        if "parse" in system_prompt.lower():
            return json.dumps({
                "platform_detected": "linkedin",
                "lead_name": "Test Lead",
                "messages": [],
                "days_since_lead_response": 3,
                "parsing_confidence": 0.9
            })
        
        if "intent" in system_prompt.lower():
            return json.dumps({
                "intent": "interested",
                "intent_confidence": 0.8,
                "buying_signals": ["Asked about pricing"],
                "objections": [],
                "ghosting_detected": False
            })
        
        if "decision" in system_prompt.lower():
            return json.dumps({
                "lead_status": "warm_stalled",
                "recommended_goal": "provide_value",
                "follow_up_recommended": True,
                "recommended_date": "2024-12-25T10:00:00"
            })
        
        if "message" in system_prompt.lower():
            return json.dumps({
                "message": "Hey! Thought you might find this case study relevant to what we discussed.",
                "tone_used": "professional",
                "strategy_used": "value_drop"
            })
        
        return json.dumps({"error": "No mock response configured"})
