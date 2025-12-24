"""Data models for AI Follow-Up Agent."""
from models.conversation import Message, Conversation, ParsedConversation
from models.lead import LeadAnalysis
from models.followup import FollowUpAction, FollowUpDecision, GeneratedMessage

__all__ = [
    "Message",
    "Conversation", 
    "ParsedConversation",
    "LeadAnalysis",
    "FollowUpAction",
    "FollowUpDecision",
    "GeneratedMessage"
]

