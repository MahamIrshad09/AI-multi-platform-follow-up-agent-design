"""Follow-up action data models."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class FollowUpDecision:
    """Decision about whether and how to follow up."""
    lead_status: str               # active, warm_stalled, cold_stalled, dead
    recommended_goal: str          # re_engage, provide_value, close, stop
    follow_up_recommended: bool
    recommended_date: Optional[str] = None
    urgency: str = "medium"        # high, medium, low, none
    strategy_reasoning: str = ""
    angle_suggestion: str = ""
    warnings: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return {
            "lead_status": self.lead_status,
            "recommended_goal": self.recommended_goal,
            "follow_up_recommended": self.follow_up_recommended,
            "recommended_date": self.recommended_date,
            "urgency": self.urgency,
            "strategy_reasoning": self.strategy_reasoning,
            "angle_suggestion": self.angle_suggestion,
            "warnings": self.warnings
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "FollowUpDecision":
        return cls(
            lead_status=data.get("lead_status", "unknown"),
            recommended_goal=data.get("recommended_goal", "stop"),
            follow_up_recommended=data.get("follow_up_recommended", False),
            recommended_date=data.get("recommended_date"),
            urgency=data.get("urgency", "medium"),
            strategy_reasoning=data.get("strategy_reasoning", ""),
            angle_suggestion=data.get("angle_suggestion", ""),
            warnings=data.get("warnings", [])
        )


@dataclass
class GeneratedMessage:
    """Generated follow-up message."""
    message: str
    tone_used: str                 # professional, friendly, casual, formal
    strategy_used: str             # pattern_interrupt, value_drop, humor, direct_close
    why_this_works: str = ""
    alternative_message: str = ""
    
    def to_dict(self) -> dict:
        return {
            "message": self.message,
            "tone_used": self.tone_used,
            "strategy_used": self.strategy_used,
            "why_this_works": self.why_this_works,
            "alternative_message": self.alternative_message
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "GeneratedMessage":
        return cls(
            message=data.get("message", ""),
            tone_used=data.get("tone_used", "professional"),
            strategy_used=data.get("strategy_used", ""),
            why_this_works=data.get("why_this_works", ""),
            alternative_message=data.get("alternative_message", "")
        )


@dataclass  
class FollowUpAction:
    """Complete follow-up action record."""
    lead_id: str
    goal: str                      # re_engage, provide_value, close, stop
    recommended_date: str
    message: str
    platform: str
    attempt_number: int
    reasoning: str
    created_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        return {
            "lead_id": self.lead_id,
            "goal": self.goal,
            "recommended_date": self.recommended_date,
            "message": self.message,
            "platform": self.platform,
            "attempt_number": self.attempt_number,
            "reasoning": self.reasoning,
            "created_at": self.created_at
        }

