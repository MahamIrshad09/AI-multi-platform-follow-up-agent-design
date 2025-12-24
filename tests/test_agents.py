"""Test suite for AI Follow-Up Agent."""
import pytest
import asyncio
from pathlib import Path

# Add parent directory to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.llm_client import MockLLMClient
from agents.parser_agent import ParserAgent
from agents.intent_agent import IntentAgent
from agents.decision_agent import DecisionAgent
from agents.message_agent import MessageAgent
from storage.json_store import JSONStore
from utils.helpers import generate_lead_id, parse_date, calculate_days_since


# ==================== HELPER TESTS ====================

class TestHelpers:
    """Test utility helper functions."""
    
    def test_generate_lead_id(self):
        """Test lead ID generation."""
        lead_id = generate_lead_id("linkedin", "John Smith")
        
        assert lead_id.startswith("linkedin_")
        assert "john_smith" in lead_id
    
    def test_generate_lead_id_special_chars(self):
        """Test lead ID with special characters."""
        lead_id = generate_lead_id("whatsapp", "José García-López")
        
        assert lead_id.startswith("whatsapp_")
        assert " " not in lead_id
    
    def test_parse_date_iso(self):
        """Test parsing ISO date."""
        date = parse_date("2024-12-15T10:00:00")
        
        assert date is not None
        assert date.year == 2024
        assert date.month == 12
        assert date.day == 15
    
    def test_parse_date_relative(self):
        """Test parsing relative dates."""
        date = parse_date("2 days ago")
        
        assert date is not None
        assert calculate_days_since(date) <= 3  # Allow some margin
    
    def test_parse_date_invalid(self):
        """Test parsing invalid date."""
        date = parse_date("not a date")
        
        # Should not crash, may return None or parsed value
        # dateutil is lenient
    
    def test_calculate_days_since_none(self):
        """Test days calculation with None."""
        days = calculate_days_since(None)
        
        assert days == 0


# ==================== STORAGE TESTS ====================

class TestJSONStore:
    """Test JSON storage system."""
    
    @pytest.fixture
    def store(self, tmp_path):
        """Create a temporary store."""
        return JSONStore(str(tmp_path / "test_data"))
    
    def test_save_and_get_lead(self, store):
        """Test saving and retrieving a lead."""
        store.save_lead("test_lead_1", {
            "name": "Test User",
            "platform": "linkedin"
        })
        
        lead = store.get_lead("test_lead_1")
        
        assert lead is not None
        assert lead["name"] == "Test User"
        assert lead["platform"] == "linkedin"
    
    def test_log_followup(self, store):
        """Test logging follow-ups."""
        store.log_followup("test_lead_1", {
            "message": "Test message",
            "strategy_used": "value_drop"
        })
        
        history = store.get_followup_history("test_lead_1")
        
        assert len(history) == 1
        assert history[0]["message"] == "Test message"
    
    def test_followup_count(self, store):
        """Test follow-up counting."""
        store.log_followup("test_lead_1", {"message": "First"})
        store.log_followup("test_lead_1", {"message": "Second"})
        
        count = store.get_followup_count("test_lead_1")
        
        assert count == 2
    
    def test_update_lead_status(self, store):
        """Test updating lead status."""
        store.save_lead("test_lead_1", {"name": "Test"})
        store.update_lead_status("test_lead_1", "warm_stalled")
        
        lead = store.get_lead("test_lead_1")
        
        assert lead["current_status"] == "warm_stalled"


# ==================== AGENT TESTS ====================

class TestAgents:
    """Test agent functionality with mock LLM."""
    
    @pytest.fixture
    def mock_llm(self):
        """Create mock LLM client."""
        return MockLLMClient()
    
    @pytest.mark.asyncio
    async def test_parser_agent(self, mock_llm):
        """Test parser agent."""
        agent = ParserAgent(mock_llm)
        
        result = await agent.run({
            "raw_chat": "Test conversation",
            "platform_hint": "linkedin"
        })
        
        assert result.get("_success") is True
        assert "platform_detected" in result
    
    @pytest.mark.asyncio
    async def test_intent_agent(self, mock_llm):
        """Test intent agent."""
        agent = IntentAgent(mock_llm)
        
        result = await agent.run({
            "parsed_messages": [
                {"sender": "me", "content": "Hi there"},
                {"sender": "lead", "content": "Sounds interesting"}
            ],
            "days_since_response": 3
        })
        
        assert result.get("_success") is True
        assert "intent" in result
    
    @pytest.mark.asyncio
    async def test_decision_agent(self, mock_llm):
        """Test decision agent."""
        agent = DecisionAgent(mock_llm)
        
        result = await agent.run({
            "intent_analysis": {"intent": "interested"},
            "platform": "linkedin",
            "days_since_response": 3,
            "message_count": 5,
            "previous_followups": [],
            "attempt_number": 1
        })
        
        assert result.get("_success") is True
        assert "lead_status" in result
        assert "follow_up_recommended" in result
    
    @pytest.mark.asyncio
    async def test_message_agent(self, mock_llm):
        """Test message agent."""
        agent = MessageAgent(mock_llm)
        
        result = await agent.run({
            "platform": "linkedin",
            "goal": "provide_value",
            "lead_name": "John",
            "intent": "interested",
            "recent_messages": []
        })
        
        assert result.get("_success") is True
        assert "message" in result
    
    @pytest.mark.asyncio
    async def test_decision_agent_max_attempts(self, mock_llm):
        """Test decision agent respects max attempts."""
        agent = DecisionAgent(mock_llm)
        
        result = await agent.run({
            "intent_analysis": {"intent": "cold"},
            "platform": "linkedin",
            "days_since_response": 10,
            "message_count": 5,
            "previous_followups": [
                {"message": "1"}, {"message": "2"},
                {"message": "3"}, {"message": "4"}, {"message": "5"}
            ],
            "attempt_number": 6
        })
        
        # Should force stop when over max attempts
        assert result.get("follow_up_recommended") is False


# ==================== INTEGRATION TESTS ====================

class TestIntegration:
    """Integration tests for the full pipeline."""
    
    @pytest.fixture
    def sample_linkedin_chat(self):
        """Load sample LinkedIn chat."""
        sample_path = Path(__file__).parent / "sample_chats" / "linkedin_sample.txt"
        if sample_path.exists():
            return sample_path.read_text()
        return """
        John Smith • VP at Company
        
        You: Hi John, interested in a demo?
        John Smith: Maybe, tell me more.
        You: Sure! We help with X, Y, Z.
        (No response)
        """
    
    @pytest.mark.asyncio
    async def test_full_pipeline_mock(self, sample_linkedin_chat):
        """Test full pipeline with mock LLM."""
        from main import FollowUpOrchestrator
        
        mock_llm = MockLLMClient()
        orchestrator = FollowUpOrchestrator(mock_llm)
        
        result = await orchestrator.analyze_and_generate(
            raw_chat=sample_linkedin_chat,
            platform_hint="linkedin"
        )
        
        assert "lead_id" in result
        assert "parsed" in result
        assert "intent_analysis" in result
        assert "decision" in result


# ==================== RUN TESTS ====================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])

