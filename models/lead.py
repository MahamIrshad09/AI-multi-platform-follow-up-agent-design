"""Lead analysis data models."""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class LeadAnalysis:
    """Result of analyzing a lead's intent and behavior."""
    lead_id: str
    intent: str                    # interested, unsure, cold, rejected
    intent_confidence: float       # 0.0 - 1.0
    buying_signals: List[str] = field(default_factory=list)
    objections: List[str] = field(default_factory=list)
    ghosting_detected: bool = False
    ghosting_trigger: Optional[str] = None
    emotional_tone: str = "neutral"  # enthusiastic, neutral, hesitant, annoyed
    key_interests: List[str] = field(default_factory=list)
    reasoning: str = ""
    
    def to_dict(self) -> dict:
        return {
            "lead_id": self.lead_id,
            "intent": self.intent,
            "intent_confidence": self.intent_confidence,
            "buying_signals": self.buying_signals,
            "objections": self.objections,
            "ghosting_detected": self.ghosting_detected,
            "ghosting_trigger": self.ghosting_trigger,
            "emotional_tone": self.emotional_tone,
            "key_interests": self.key_interests,
            "reasoning": self.reasoning
        }
    
    @classmethod
    def from_dict(cls, data: dict, lead_id: str = "") -> "LeadAnalysis":
        return cls(
            lead_id=lead_id or data.get("lead_id", ""),
            intent=data.get("intent", "unknown"),
            intent_confidence=data.get("intent_confidence", 0.5),
            buying_signals=data.get("buying_signals", []),
            objections=data.get("objections", []),
            ghosting_detected=data.get("ghosting_detected", False),
            ghosting_trigger=data.get("ghosting_trigger"),
            emotional_tone=data.get("emotional_tone", "neutral"),
            key_interests=data.get("key_interests", []),
            reasoning=data.get("reasoning", "")
        )

