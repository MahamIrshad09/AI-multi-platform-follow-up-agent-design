"""Conversation data models."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class Message:
    """Represents a single message in a conversation."""
    sender: str                    # "me" (sales rep) or "lead" (prospect)
    content: str
    timestamp: Optional[datetime] = None
    
    def to_dict(self) -> dict:
        return {
            "sender": self.sender,
            "content": self.content,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None
        }


@dataclass
class Conversation:
    """Represents a full conversation with a lead."""
    lead_id: str
    lead_name: str
    platform: str
    messages: List[Message] = field(default_factory=list)
    last_response_date: Optional[datetime] = None
    days_since_response: int = 0
    
    def to_dict(self) -> dict:
        return {
            "lead_id": self.lead_id,
            "lead_name": self.lead_name,
            "platform": self.platform,
            "messages": [m.to_dict() for m in self.messages],
            "last_response_date": self.last_response_date.isoformat() if self.last_response_date else None,
            "days_since_response": self.days_since_response
        }


@dataclass
class ParsedConversation:
    """Result of parsing a raw chat input."""
    platform_detected: str
    lead_name: str
    messages: List[dict]
    last_lead_response_date: Optional[str]
    days_since_lead_response: int
    parsing_confidence: float
    raw_input: str = ""
    
    def to_dict(self) -> dict:
        return {
            "platform_detected": self.platform_detected,
            "lead_name": self.lead_name,
            "messages": self.messages,
            "last_lead_response_date": self.last_lead_response_date,
            "days_since_lead_response": self.days_since_lead_response,
            "parsing_confidence": self.parsing_confidence
        }

