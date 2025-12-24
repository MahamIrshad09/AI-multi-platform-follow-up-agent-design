"""Message Generation Agent - Creates human-like follow-up messages."""
import json
from typing import Any, Dict, List

from agents.base_agent import BaseAgent
from prompts.message_prompts import MESSAGE_SYSTEM_PROMPT
from config import Platform, PLATFORM_SETTINGS


class MessageAgent(BaseAgent):
    """Agent responsible for generating follow-up messages."""
    
    # Banned phrases that trigger spam detection
    BANNED_PHRASES = [
        "just checking in",
        "following up",
        "circling back",
        "touch base",
        "hope this finds you well",
        "per my last",
        "as discussed",
        "quick question"
    ]
    
    @property
    def system_prompt(self) -> str:
        return MESSAGE_SYSTEM_PROMPT
    
    def build_user_prompt(self, context: Dict[str, Any]) -> str:
        """
        Build message generation prompt.
        
        Expected context keys:
            - platform: Communication platform
            - goal: Follow-up goal (re_engage, provide_value, close)
            - angle_suggestion: Suggested hook/topic
            - lead_name: Lead's name
            - intent: Lead's intent level
            - key_interests: What the lead cares about
            - objections: Known objections
            - recent_messages: Last few messages
            - previous_followups: Messages already sent
        """
        platform_str = context.get("platform", "linkedin")
        
        # Get platform settings
        try:
            platform = Platform(platform_str)
            settings = PLATFORM_SETTINGS[platform]
        except (ValueError, KeyError):
            platform = Platform.LINKEDIN
            settings = PLATFORM_SETTINGS[Platform.LINKEDIN]
        
        goal = context.get("goal", "re_engage")
        angle = context.get("angle_suggestion", "your choice based on context")
        lead_name = context.get("lead_name", "there")
        intent = context.get("intent", "unknown")
        key_interests = context.get("key_interests", [])
        objections = context.get("objections", [])
        recent_messages = context.get("recent_messages", [])
        previous_followups = context.get("previous_followups", [])
        warnings = context.get("warnings", [])
        
        # Format recent messages
        formatted_recent = self._format_recent_messages(recent_messages)
        
        # Format previous follow-ups
        formatted_previous = self._format_previous_followups(previous_followups)
        
        return f"""Generate a follow-up message:

## PLATFORM SETTINGS
- Platform: {platform.value}
- Required tone: {settings.tone}
- Max length: {settings.max_length} characters
- Style guide: {settings.style_notes}

## FOLLOW-UP GOAL
Goal: {goal}
Suggested angle: {angle}

## LEAD INFORMATION
- Name: {lead_name}
- Intent level: {intent}
- Key interests: {', '.join(key_interests) if key_interests else 'Not identified'}
- Known objections: {', '.join(objections) if objections else 'None identified'}

## RECENT CONVERSATION
{formatted_recent}

## PREVIOUSLY SENT FOLLOW-UPS (DO NOT REPEAT THESE)
{formatted_previous}

## WARNINGS
{chr(10).join(f'- {w}' for w in warnings) if warnings else 'None'}

Generate a message that feels human, matches the platform tone, and achieves the goal. Remember: 2-3 sentences MAX."""
    
    def _format_recent_messages(self, messages: List[Dict]) -> str:
        """Format recent messages for context."""
        if not messages:
            return "No recent messages provided."
        
        lines = []
        for msg in messages[-5:]:  # Last 5 messages max
            sender = msg.get("sender", "unknown").upper()
            content = msg.get("content", "")
            lines.append(f"[{sender}]: {content}")
        
        return "\n".join(lines)
    
    def _format_previous_followups(self, followups: List) -> str:
        """Format previous follow-ups to avoid repetition."""
        if not followups:
            return "None - this is the first follow-up."
        
        if isinstance(followups[0], str):
            # List of message strings
            return "\n".join(f"- \"{fu}\"" for fu in followups)
        elif isinstance(followups[0], dict):
            # List of follow-up dicts
            return "\n".join(f"- \"{fu.get('message', '')}\"" for fu in followups)
        
        return "None"
    
    def _check_banned_phrases(self, message: str) -> List[str]:
        """Check message for banned phrases."""
        message_lower = message.lower()
        found = []
        
        for phrase in self.BANNED_PHRASES:
            if phrase in message_lower:
                found.append(phrase)
        
        return found
    
    def post_process(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Post-process generated message.
        
        Args:
            result: Raw result from LLM
            
        Returns:
            Cleaned and validated result
        """
        # Ensure required fields
        defaults = {
            "message": "",
            "tone_used": "professional",
            "strategy_used": "unknown",
            "why_this_works": "",
            "alternative_message": ""
        }
        
        for key, default in defaults.items():
            if key not in result:
                result[key] = default
        
        # Check for banned phrases
        banned_found = self._check_banned_phrases(result.get("message", ""))
        if banned_found:
            result["_warnings"] = result.get("_warnings", [])
            result["_warnings"].append(f"Message contains banned phrases: {banned_found}")
        
        # Check message length
        message = result.get("message", "")
        if len(message) > 500:  # Arbitrary max
            result["_warnings"] = result.get("_warnings", [])
            result["_warnings"].append("Message may be too long")
        
        # Count sentences (rough check)
        sentence_count = message.count('.') + message.count('!') + message.count('?')
        if sentence_count > 4:
            result["_warnings"] = result.get("_warnings", [])
            result["_warnings"].append(f"Message has {sentence_count} sentences (target: 2-3)")
        
        return result
    
    async def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute message generation and post-process results."""
        result = await super().run(context)
        
        if result.get("_success"):
            result = self.post_process(result)
        
        return result

