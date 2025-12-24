"""Helper utilities for the follow-up agent."""
import re
import hashlib
from datetime import datetime, timedelta
from typing import Optional
from dateutil import parser as date_parser


def generate_lead_id(
    platform: str,
    lead_name: str,
    timestamp: Optional[datetime] = None
) -> str:
    """
    Generate a unique lead ID.
    
    Args:
        platform: Communication platform
        lead_name: Lead's name
        timestamp: Optional timestamp (defaults to now)
        
    Returns:
        Unique lead ID string
    """
    timestamp = timestamp or datetime.now()
    
    # Clean the name
    clean_name = re.sub(r'[^a-zA-Z0-9]', '_', lead_name.lower().strip())
    clean_name = re.sub(r'_+', '_', clean_name)  # Remove multiple underscores
    clean_name = clean_name[:30]  # Limit length
    
    # Create ID
    date_str = timestamp.strftime("%Y%m%d")
    
    return f"{platform.lower()}_{clean_name}_{date_str}"


def parse_date(date_string: str) -> Optional[datetime]:
    """
    Parse a date string into a datetime object.
    
    Handles various formats:
    - ISO 8601
    - "Dec 15, 2024"
    - "12/15/2024"
    - "15-12-2024"
    - Relative like "2 days ago"
    
    Args:
        date_string: String to parse
        
    Returns:
        datetime object or None if parsing fails
    """
    if not date_string:
        return None
    
    date_string = date_string.strip()
    
    # Handle relative dates
    relative_patterns = [
        (r'(\d+)\s*days?\s*ago', lambda m: datetime.now() - timedelta(days=int(m.group(1)))),
        (r'(\d+)\s*hours?\s*ago', lambda m: datetime.now() - timedelta(hours=int(m.group(1)))),
        (r'(\d+)\s*weeks?\s*ago', lambda m: datetime.now() - timedelta(weeks=int(m.group(1)))),
        (r'yesterday', lambda m: datetime.now() - timedelta(days=1)),
        (r'today', lambda m: datetime.now()),
    ]
    
    for pattern, handler in relative_patterns:
        match = re.search(pattern, date_string.lower())
        if match:
            return handler(match)
    
    # Try dateutil parser for other formats
    try:
        return date_parser.parse(date_string, fuzzy=True)
    except (ValueError, TypeError):
        return None


def calculate_days_since(date: Optional[datetime]) -> int:
    """
    Calculate days since a given date.
    
    Args:
        date: The date to calculate from
        
    Returns:
        Number of days since the date (0 if date is None or in the future)
    """
    if not date:
        return 0
    
    now = datetime.now()
    
    # If date has no timezone but now does, or vice versa, strip both
    if date.tzinfo is None:
        now = now.replace(tzinfo=None)
    
    delta = now - date
    
    return max(0, delta.days)


def truncate_message(message: str, max_length: int = 100) -> str:
    """
    Truncate a message for display.
    
    Args:
        message: Message to truncate
        max_length: Maximum length
        
    Returns:
        Truncated message with ellipsis if needed
    """
    if len(message) <= max_length:
        return message
    
    return message[:max_length - 3] + "..."


def extract_name_from_text(text: str) -> Optional[str]:
    """
    Try to extract a person's name from text.
    
    Args:
        text: Text that may contain a name
        
    Returns:
        Extracted name or None
    """
    # Common patterns
    patterns = [
        r"^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)",  # "John Smith"
        r"Hi\s+([A-Z][a-z]+)",  # "Hi John"
        r"Dear\s+([A-Z][a-z]+)",  # "Dear John"
        r"@(\w+)",  # "@username"
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1)
    
    return None


def clean_message_content(content: str) -> str:
    """
    Clean up message content from artifacts.
    
    Args:
        content: Raw message content
        
    Returns:
        Cleaned message
    """
    # Remove common artifacts
    content = re.sub(r'\[image\]', '', content, flags=re.IGNORECASE)
    content = re.sub(r'\[voice note.*?\]', '', content, flags=re.IGNORECASE)
    content = re.sub(r'\[sticker\]', '', content, flags=re.IGNORECASE)
    content = re.sub(r'✓✓?', '', content)  # WhatsApp checkmarks
    content = re.sub(r'Seen\s*$', '', content, flags=re.IGNORECASE)
    
    # Clean whitespace
    content = re.sub(r'\s+', ' ', content)
    content = content.strip()
    
    return content


def is_valid_platform(platform: str) -> bool:
    """Check if a platform string is valid."""
    valid = ["linkedin", "whatsapp", "email", "instagram"]
    return platform.lower() in valid


def format_for_display(analysis_result: dict) -> str:
    """
    Format an analysis result for human-readable display.
    
    Args:
        analysis_result: Full analysis result dictionary
        
    Returns:
        Formatted string for display
    """
    lines = []
    
    # Header
    lead_name = analysis_result.get("parsed", {}).get("lead_name", "Unknown")
    platform = analysis_result.get("parsed", {}).get("platform_detected", "unknown")
    lines.append(f"📊 Analysis for {lead_name} ({platform})")
    lines.append("=" * 50)
    
    # Intent
    intent = analysis_result.get("intent_analysis", {})
    lines.append(f"\n🎯 Intent: {intent.get('intent', 'unknown').upper()}")
    lines.append(f"   Confidence: {intent.get('intent_confidence', 0):.0%}")
    
    if intent.get("ghosting_detected"):
        lines.append(f"   ⚠️ Ghosting detected: {intent.get('ghosting_trigger', 'Unknown reason')}")
    
    # Decision
    decision = analysis_result.get("decision", {})
    lines.append(f"\n📋 Status: {decision.get('lead_status', 'unknown').replace('_', ' ').title()}")
    lines.append(f"   Recommended action: {decision.get('recommended_goal', 'stop').replace('_', ' ').title()}")
    
    if decision.get("follow_up_recommended"):
        lines.append(f"   📅 Follow up by: {decision.get('recommended_date', 'ASAP')}")
    
    # Generated message
    msg = analysis_result.get("generated_message", {})
    if msg and msg.get("message"):
        lines.append(f"\n💬 Suggested Message:")
        lines.append(f"   \"{msg.get('message')}\"")
        lines.append(f"   Strategy: {msg.get('strategy_used', 'unknown')}")
        
        if msg.get("alternative_message"):
            lines.append(f"\n   Alternative: \"{msg.get('alternative_message')}\"")
    
    return "\n".join(lines)

