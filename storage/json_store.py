"""JSON-based storage system for leads, conversations, and follow-ups."""
import json
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Any
import logging

logger = logging.getLogger(__name__)


class JSONStore:
    """
    Simple JSON file-based storage for the follow-up agent.
    
    Stores data in three files:
    - leads.json: Lead profiles and current status
    - conversations.json: Parsed conversation histories
    - followups.json: Follow-up attempt logs
    """
    
    def __init__(self, data_dir: str = "storage/data"):
        """
        Initialize the JSON store.
        
        Args:
            data_dir: Directory path for storing JSON files
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.leads_file = self.data_dir / "leads.json"
        self.followups_file = self.data_dir / "followups.json"
        self.conversations_file = self.data_dir / "conversations.json"
        
        # Initialize files if they don't exist
        self._init_files()
    
    def _init_files(self):
        """Create empty JSON files if they don't exist."""
        for file in [self.leads_file, self.followups_file, self.conversations_file]:
            if not file.exists():
                self._save(file, {})
                logger.info(f"Created {file}")
    
    def _load(self, file: Path) -> Dict:
        """Load data from a JSON file."""
        try:
            if file.exists():
                return json.loads(file.read_text(encoding="utf-8"))
            return {}
        except json.JSONDecodeError as e:
            logger.error(f"Error loading {file}: {e}")
            return {}
    
    def _save(self, file: Path, data: Dict):
        """Save data to a JSON file."""
        try:
            file.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
        except Exception as e:
            logger.error(f"Error saving {file}: {e}")
    
    # ==================== LEAD OPERATIONS ====================
    
    def save_lead(self, lead_id: str, lead_data: Dict[str, Any]) -> bool:
        """
        Save or update a lead profile.
        
        Args:
            lead_id: Unique identifier for the lead
            lead_data: Lead profile data
            
        Returns:
            True if successful
        """
        data = self._load(self.leads_file)
        
        if lead_id in data:
            # Update existing
            data[lead_id].update(lead_data)
            data[lead_id]["updated_at"] = datetime.now().isoformat()
        else:
            # Create new
            lead_data["created_at"] = datetime.now().isoformat()
            lead_data["updated_at"] = datetime.now().isoformat()
            data[lead_id] = lead_data
        
        self._save(self.leads_file, data)
        logger.info(f"Saved lead: {lead_id}")
        return True
    
    def get_lead(self, lead_id: str) -> Optional[Dict]:
        """Get a lead profile by ID."""
        data = self._load(self.leads_file)
        return data.get(lead_id)
    
    def get_all_leads(self) -> Dict[str, Dict]:
        """Get all lead profiles."""
        return self._load(self.leads_file)
    
    def update_lead_status(self, lead_id: str, status: str) -> bool:
        """Update a lead's status."""
        data = self._load(self.leads_file)
        
        if lead_id in data:
            data[lead_id]["current_status"] = status
            data[lead_id]["status_updated_at"] = datetime.now().isoformat()
            self._save(self.leads_file, data)
            return True
        
        return False
    
    # ==================== FOLLOW-UP OPERATIONS ====================
    
    def log_followup(self, lead_id: str, followup_data: Dict[str, Any]) -> bool:
        """
        Log a follow-up attempt for a lead.
        
        Args:
            lead_id: Lead identifier
            followup_data: Follow-up details including message, strategy, etc.
            
        Returns:
            True if successful
        """
        data = self._load(self.followups_file)
        
        if lead_id not in data:
            data[lead_id] = []
        
        followup_entry = {
            "timestamp": datetime.now().isoformat(),
            "attempt_number": len(data[lead_id]) + 1,
            **followup_data
        }
        
        data[lead_id].append(followup_entry)
        self._save(self.followups_file, data)
        
        logger.info(f"Logged follow-up #{followup_entry['attempt_number']} for {lead_id}")
        return True
    
    def get_followup_history(self, lead_id: str) -> List[Dict]:
        """
        Get previous follow-ups sent to a lead.
        
        Args:
            lead_id: Lead identifier
            
        Returns:
            List of follow-up records
        """
        data = self._load(self.followups_file)
        entries = data.get(lead_id, [])
        
        # Format for agent use
        return [
            {
                "date": e.get("timestamp"),
                "message": e.get("message"),
                "strategy": e.get("strategy_used"),
                "goal": e.get("goal"),
                "attempt_number": e.get("attempt_number")
            }
            for e in entries
        ]
    
    def get_followup_count(self, lead_id: str) -> int:
        """Get the number of follow-ups sent to a lead."""
        data = self._load(self.followups_file)
        return len(data.get(lead_id, []))
    
    # ==================== CONVERSATION OPERATIONS ====================
    
    def save_conversation(self, lead_id: str, conversation_data: Dict[str, Any]) -> bool:
        """
        Save a parsed conversation.
        
        Args:
            lead_id: Lead identifier
            conversation_data: Parsed conversation data
            
        Returns:
            True if successful
        """
        data = self._load(self.conversations_file)
        
        data[lead_id] = {
            "last_updated": datetime.now().isoformat(),
            **conversation_data
        }
        
        self._save(self.conversations_file, data)
        logger.info(f"Saved conversation for {lead_id}")
        return True
    
    def get_conversation(self, lead_id: str) -> Optional[Dict]:
        """Get a stored conversation by lead ID."""
        data = self._load(self.conversations_file)
        return data.get(lead_id)
    
    # ==================== ANALYSIS LOGGING ====================
    
    def log_analysis(self, lead_id: str, analysis_result: Dict[str, Any]) -> bool:
        """
        Log a complete analysis result (for debugging and tracking).
        
        Args:
            lead_id: Lead identifier
            analysis_result: Complete analysis output
            
        Returns:
            True if successful
        """
        # Update lead profile with latest analysis
        lead_data = {
            "lead_id": lead_id,
            "name": analysis_result.get("parsed", {}).get("lead_name", "Unknown"),
            "platform": analysis_result.get("parsed", {}).get("platform_detected"),
            "current_status": analysis_result.get("decision", {}).get("lead_status"),
            "last_intent": analysis_result.get("intent_analysis", {}).get("intent"),
            "last_analysis_at": datetime.now().isoformat(),
            "total_followups_sent": self.get_followup_count(lead_id)
        }
        self.save_lead(lead_id, lead_data)
        
        # Save conversation
        parsed = analysis_result.get("parsed", {})
        if parsed:
            self.save_conversation(lead_id, parsed)
        
        # Log follow-up if one was generated
        generated = analysis_result.get("generated_message")
        if generated and generated.get("message"):
            self.log_followup(lead_id, {
                "message": generated.get("message"),
                "strategy_used": generated.get("strategy_used"),
                "tone_used": generated.get("tone_used"),
                "goal": analysis_result.get("decision", {}).get("recommended_goal"),
                "full_analysis": analysis_result
            })
        
        return True
    
    # ==================== UTILITY ====================
    
    def get_active_leads(self) -> List[Dict]:
        """Get all leads that are not 'dead' status."""
        all_leads = self.get_all_leads()
        
        return [
            {"lead_id": lid, **data}
            for lid, data in all_leads.items()
            if data.get("current_status") != "dead"
        ]
    
    def get_leads_needing_followup(self, max_attempts: int = 4) -> List[Dict]:
        """
        Get leads that may need follow-up attention.
        
        Args:
            max_attempts: Maximum follow-up attempts allowed
            
        Returns:
            List of leads needing attention
        """
        all_leads = self.get_all_leads()
        needs_attention = []
        
        for lid, data in all_leads.items():
            status = data.get("current_status", "unknown")
            followup_count = self.get_followup_count(lid)
            
            if status != "dead" and followup_count < max_attempts:
                needs_attention.append({
                    "lead_id": lid,
                    "followup_count": followup_count,
                    **data
                })
        
        return needs_attention
    
    def clear_all_data(self) -> bool:
        """Clear all stored data (use with caution!)."""
        try:
            self._save(self.leads_file, {})
            self._save(self.followups_file, {})
            self._save(self.conversations_file, {})
            logger.warning("All data cleared!")
            return True
        except Exception as e:
            logger.error(f"Error clearing data: {e}")
            return False

