"""
Configuration and constants for AI Follow-Up Agent
"""
from enum import Enum
from dataclasses import dataclass
from typing import Dict


class Platform(Enum):
    """Supported communication platforms."""
    LINKEDIN = "linkedin"
    WHATSAPP = "whatsapp"
    EMAIL = "email"
    INSTAGRAM = "instagram"


class LeadStatus(Enum):
    """Lead engagement status classification."""
    ACTIVE = "active"              # Responded within 48 hours
    WARM_STALLED = "warm_stalled"  # 2-5 days no response, previously showed interest
    COLD_STALLED = "cold_stalled"  # 5-14 days no response
    DEAD = "dead"                  # 14+ days silence or explicit rejection


class LeadIntent(Enum):
    """Lead intent classification."""
    INTERESTED = "interested"      # Positive signals, asks questions
    UNSURE = "unsure"              # Vague, non-committal responses
    COLD = "cold"                  # Short responses, delays
    REJECTED = "rejected"          # Explicit no or unsubscribe


class FollowUpGoal(Enum):
    """Follow-up action goals."""
    RE_ENGAGE = "re_engage"        # Bring back ghosted lead
    PROVIDE_VALUE = "provide_value" # Share useful content
    CLOSE = "close"                # Push for decision
    STOP = "stop"                  # No more follow-ups


@dataclass
class PlatformConfig:
    """Platform-specific messaging configuration."""
    tone: str
    max_length: int
    style_notes: str


# Platform-specific settings for message generation
PLATFORM_SETTINGS: Dict[Platform, PlatformConfig] = {
    Platform.LINKEDIN: PlatformConfig(
        tone="professional",
        max_length=300,
        style_notes="Business-focused, respect their time, mention mutual value. No emojis."
    ),
    Platform.WHATSAPP: PlatformConfig(
        tone="friendly",
        max_length=150,
        style_notes="Casual but purposeful, one emoji max if natural, conversational."
    ),
    Platform.EMAIL: PlatformConfig(
        tone="formal",
        max_length=400,
        style_notes="Clear purpose, structured paragraphs, professional sign-off."
    ),
    Platform.INSTAGRAM: PlatformConfig(
        tone="casual",
        max_length=100,
        style_notes="Very brief, authentic, story-reply style, avoid sales-y language."
    )
}

# Follow-up attempt limits
MAX_FOLLOWUP_ATTEMPTS = 4

# Recommended follow-up intervals in days based on lead status
FOLLOWUP_INTERVALS = {
    LeadStatus.ACTIVE: 1,           # 1 day
    LeadStatus.WARM_STALLED: 3,     # 3 days
    LeadStatus.COLD_STALLED: 7,     # 7 days
    LeadStatus.DEAD: None           # Stop - no follow-up
}

# Days thresholds for status classification
STATUS_THRESHOLDS = {
    "active_max_days": 2,           # Up to 2 days = active
    "warm_max_days": 5,             # 2-5 days = warm stalled
    "cold_max_days": 14,            # 5-14 days = cold stalled
    # Beyond 14 days = dead
}

# LLM Configuration
DEFAULT_LLM_MODEL = "gpt-4o"
DEFAULT_TEMPERATURE = 0.7

