"""
AI Multi-Platform Follow-Up Agent
Main entry point and API server.
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pathlib import Path

from agents.parser_agent import ParserAgent
from agents.intent_agent import IntentAgent
from agents.decision_agent import DecisionAgent
from agents.message_agent import MessageAgent
from storage.json_store import JSONStore
from utils.llm_client import LLMClient
from utils.helpers import generate_lead_id, format_for_display
from config import MAX_FOLLOWUP_ATTEMPTS

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ==================== ORCHESTRATOR ====================

class FollowUpOrchestrator:
    """
    Main orchestrator that coordinates all agents in the follow-up pipeline.
    
    Pipeline: Parse → Analyze Intent → Make Decision → Generate Message
    """
    
    def __init__(self, llm_client: LLMClient):
        """Initialize orchestrator with all agents."""
        self.parser = ParserAgent(llm_client)
        self.intent_analyzer = IntentAgent(llm_client)
        self.decision_maker = DecisionAgent(llm_client)
        self.message_generator = MessageAgent(llm_client)
        self.store = JSONStore()
        
        logger.info("FollowUpOrchestrator initialized")
    
    async def analyze_and_generate(
        self,
        raw_chat: str,
        platform_hint: Optional[str] = None,
        lead_id: Optional[str] = None,
        auto_reply_mode: bool = False
    ) -> dict:
        """
        Run the full analysis pipeline.
        
        Args:
            raw_chat: Pasted conversation text
            platform_hint: Optional platform hint (linkedin, whatsapp, etc.)
            lead_id: Optional existing lead ID
            auto_reply_mode: If True, suggests instant reply drafts
            
        Returns:
            Complete analysis result with generated message
        """
        current_date = datetime.now().strftime("%Y-%m-%d")
        
        logger.info("Starting analysis pipeline...")
        
        # Step 1: Parse conversation
        logger.info("Step 1: Parsing conversation...")
        parsed = await self.parser.run({
            "raw_chat": raw_chat,
            "platform_hint": platform_hint,
            "current_date": current_date
        })
        
        if not parsed.get("_success"):
            logger.error(f"Parsing failed: {parsed.get('_error')}")
            return {"error": "Failed to parse conversation", "details": parsed}
        
        # Step 2: Analyze intent
        logger.info("Step 2: Analyzing intent...")
        intent = await self.intent_analyzer.run({
            "parsed_messages": parsed.get("messages", []),
            "days_since_response": parsed.get("days_since_lead_response", 0),
            "platform": parsed.get("platform_detected", "unknown")
        })
        
        if not intent.get("_success"):
            logger.error(f"Intent analysis failed: {intent.get('_error')}")
        
        # Step 3: Get or generate lead ID
        if not lead_id:
            lead_id = generate_lead_id(
                platform=parsed.get("platform_detected", "unknown"),
                lead_name=parsed.get("lead_name", "unknown")
            )
        
        # Step 4: Get follow-up history
        history = self.store.get_followup_history(lead_id)
        attempt_number = len(history) + 1
        
        logger.info(f"Lead: {lead_id}, Attempt: {attempt_number}")
        
        # Step 5: Make follow-up decision
        logger.info("Step 3: Making follow-up decision...")
        decision = await self.decision_maker.run({
            "intent_analysis": intent,
            "platform": parsed.get("platform_detected"),
            "days_since_response": parsed.get("days_since_lead_response"),
            "message_count": len(parsed.get("messages", [])),
            "previous_followups": history,
            "attempt_number": attempt_number,
            "current_date": current_date
        })
        
        if not decision.get("_success"):
            logger.error(f"Decision making failed: {decision.get('_error')}")
        
        # Step 6: Generate message (if follow-up recommended)
        message_result = None
        if decision.get("follow_up_recommended", False):
            logger.info("Step 4: Generating follow-up message...")
            message_result = await self.message_generator.run({
                "platform": parsed.get("platform_detected"),
                "goal": decision.get("recommended_goal"),
                "angle_suggestion": decision.get("angle_suggestion"),
                "lead_name": parsed.get("lead_name"),
                "intent": intent.get("intent"),
                "key_interests": intent.get("key_interests", []),
                "objections": intent.get("objections", []),
                "recent_messages": parsed.get("messages", [])[-5:],
                "previous_followups": [f.get("message") for f in history if f.get("message")],
                "warnings": decision.get("warnings", [])
            })
            
            if not message_result.get("_success"):
                logger.error(f"Message generation failed: {message_result.get('_error')}")
        else:
            logger.info("No follow-up recommended - skipping message generation")
        
        # Step 7: Compile result
        result = {
            "lead_id": lead_id,
            "timestamp": datetime.now().isoformat(),
            "parsed": {
                "platform_detected": parsed.get("platform_detected"),
                "lead_name": parsed.get("lead_name"),
                "message_count": len(parsed.get("messages", [])),
                "days_since_lead_response": parsed.get("days_since_lead_response"),
                "parsing_confidence": parsed.get("parsing_confidence")
            },
            "intent_analysis": {
                "intent": intent.get("intent"),
                "intent_confidence": intent.get("intent_confidence"),
                "buying_signals": intent.get("buying_signals", []),
                "objections": intent.get("objections", []),
                "ghosting_detected": intent.get("ghosting_detected", False),
                "ghosting_trigger": intent.get("ghosting_trigger"),
                "emotional_tone": intent.get("emotional_tone"),
                "key_interests": intent.get("key_interests", []),
                "reasoning": intent.get("reasoning")
            },
            "decision": {
                "lead_status": decision.get("lead_status"),
                "recommended_goal": decision.get("recommended_goal"),
                "follow_up_recommended": decision.get("follow_up_recommended"),
                "recommended_date": decision.get("recommended_date"),
                "urgency": decision.get("urgency"),
                "strategy_reasoning": decision.get("strategy_reasoning"),
                "angle_suggestion": decision.get("angle_suggestion"),
                "warnings": decision.get("warnings", [])
            },
            "generated_message": message_result if message_result else None,
            "attempt_number": attempt_number,
            "max_attempts": MAX_FOLLOWUP_ATTEMPTS
        }
        
        # Step 8: Log to storage
        self.store.log_analysis(lead_id, result)
        
        logger.info(f"Analysis complete for {lead_id}")
        
        return result
    
    async def quick_reply(self, raw_chat: str, platform_hint: Optional[str] = None) -> dict:
        """
        Quick reply mode - faster analysis for immediate response suggestions.
        
        Args:
            raw_chat: The conversation
            platform_hint: Optional platform
            
        Returns:
            Just the suggested reply message
        """
        result = await self.analyze_and_generate(raw_chat, platform_hint, auto_reply_mode=True)
        
        return {
            "lead_name": result.get("parsed", {}).get("lead_name"),
            "platform": result.get("parsed", {}).get("platform_detected"),
            "suggested_reply": result.get("generated_message", {}).get("message") if result.get("generated_message") else None,
            "alternative_reply": result.get("generated_message", {}).get("alternative_message") if result.get("generated_message") else None,
            "should_reply": result.get("decision", {}).get("follow_up_recommended", False),
            "reason": result.get("decision", {}).get("strategy_reasoning")
        }


# ==================== API MODELS ====================

class ChatAnalysisRequest(BaseModel):
    """Request model for chat analysis."""
    raw_chat: str = Field(..., description="The pasted conversation text")
    platform_hint: Optional[str] = Field(None, description="Platform hint: linkedin, whatsapp, email, instagram")
    lead_id: Optional[str] = Field(None, description="Existing lead ID if known")
    
    class Config:
        json_schema_extra = {
            "example": {
                "raw_chat": """John Smith • VP of Operations at TechCorp

Dec 15, 2024

You: Hi John, noticed TechCorp recently expanded to APAC - congrats! We help ops teams streamline cross-border workflows. Worth a quick chat?

John Smith: Thanks! Yes we're scaling fast. What kind of solutions do you offer?

You: We have an automation platform that reduces manual handoffs by 60%. Happy to show you a quick demo?

John Smith: Sounds interesting. Let me check with my team and get back to you.

(No response since Dec 16)""",
                "platform_hint": "linkedin"
            }
        }


class QuickReplyRequest(BaseModel):
    """Request model for quick reply mode."""
    raw_chat: str = Field(..., description="The conversation text")
    platform_hint: Optional[str] = Field(None, description="Platform hint")


class LeadStatusResponse(BaseModel):
    """Response model for lead status."""
    lead_id: str
    name: str
    platform: Optional[str]
    current_status: Optional[str]
    total_followups: int
    last_intent: Optional[str]


# ==================== FASTAPI APP ====================

# Global orchestrator instance
orchestrator: Optional[FollowUpOrchestrator] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup resources."""
    global orchestrator
    
    try:
        llm_client = LLMClient()
        orchestrator = FollowUpOrchestrator(llm_client)
        logger.info("Application started successfully")
    except ValueError as e:
        logger.warning(f"LLM client not initialized: {e}")
        logger.warning("Set OPENAI_API_KEY environment variable to enable AI features")
    
    yield
    
    logger.info("Application shutting down")


app = FastAPI(
    title="AI Multi-Platform Follow-Up Agent",
    description="""
    An intelligent sales follow-up agent that analyzes conversations and generates 
    human-like follow-up messages for LinkedIn, WhatsApp, Email, and Instagram.
    
    ## Features
    - 🔍 Conversation parsing and platform detection
    - 🎯 Lead intent analysis
    - 📊 Follow-up decision making
    - ✍️ Human-like message generation
    - 📝 Follow-up attempt tracking
    """,
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static frontend
static_dir = Path(__file__).resolve().parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/ui", include_in_schema=False)
async def serve_ui():
    """Serve the lightweight web UI."""
    index_path = static_dir / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    raise HTTPException(status_code=404, detail="UI not found")


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "AI Follow-Up Agent",
        "version": "1.0.0"
    }


@app.post("/analyze")
async def analyze_chat(request: ChatAnalysisRequest):
    """
    Analyze a conversation and generate follow-up recommendations.
    
    This is the main endpoint that runs the full analysis pipeline:
    1. Parse the conversation
    2. Analyze lead intent
    3. Decide on follow-up strategy
    4. Generate a personalized message
    """
    if not orchestrator:
        raise HTTPException(
            status_code=503,
            detail="Service not initialized. Check OPENAI_API_KEY environment variable."
        )
    
    try:
        result = await orchestrator.analyze_and_generate(
            raw_chat=request.raw_chat,
            platform_hint=request.platform_hint,
            lead_id=request.lead_id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/quick-reply")
async def quick_reply(request: QuickReplyRequest):
    """
    Quick reply mode - get an instant reply suggestion.
    
    Faster endpoint that returns just the suggested message without full analysis details.
    """
    if not orchestrator:
        raise HTTPException(
            status_code=503,
            detail="Service not initialized. Check OPENAI_API_KEY environment variable."
        )
    
    try:
        result = await orchestrator.quick_reply(
            raw_chat=request.raw_chat,
            platform_hint=request.platform_hint
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Quick reply failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/leads")
async def get_all_leads():
    """Get all tracked leads."""
    store = JSONStore()
    leads = store.get_all_leads()
    
    return {
        "total": len(leads),
        "leads": [
            {
                "lead_id": lid,
                "name": data.get("name", "Unknown"),
                "platform": data.get("platform"),
                "current_status": data.get("current_status"),
                "total_followups": data.get("total_followups_sent", 0),
                "last_intent": data.get("last_intent")
            }
            for lid, data in leads.items()
        ]
    }


@app.get("/leads/{lead_id}")
async def get_lead(lead_id: str):
    """Get details for a specific lead."""
    store = JSONStore()
    lead = store.get_lead(lead_id)
    
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    history = store.get_followup_history(lead_id)
    
    return {
        "lead": lead,
        "followup_history": history
    }


@app.get("/leads/{lead_id}/history")
async def get_lead_history(lead_id: str):
    """Get follow-up history for a lead."""
    store = JSONStore()
    history = store.get_followup_history(lead_id)
    
    return {
        "lead_id": lead_id,
        "total_followups": len(history),
        "history": history
    }


@app.get("/leads/status/{status}")
async def get_leads_by_status(status: str):
    """Get all leads with a specific status."""
    valid_statuses = ["active", "warm_stalled", "cold_stalled", "dead"]
    
    if status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {valid_statuses}"
        )
    
    store = JSONStore()
    all_leads = store.get_all_leads()
    
    filtered = [
        {"lead_id": lid, **data}
        for lid, data in all_leads.items()
        if data.get("current_status") == status
    ]
    
    return {
        "status": status,
        "count": len(filtered),
        "leads": filtered
    }


@app.get("/needs-followup")
async def get_leads_needing_followup():
    """Get leads that need follow-up attention."""
    store = JSONStore()
    leads = store.get_leads_needing_followup(MAX_FOLLOWUP_ATTEMPTS)
    
    return {
        "count": len(leads),
        "leads": leads
    }


# ==================== CLI MODE ====================

async def cli_mode():
    """Interactive CLI mode for testing."""
    print("\n" + "="*60)
    print("🤖 AI Multi-Platform Follow-Up Agent - CLI Mode")
    print("="*60)
    
    try:
        llm_client = LLMClient()
        orchestrator = FollowUpOrchestrator(llm_client)
    except ValueError as e:
        print(f"\n❌ Error: {e}")
        print("Please set OPENAI_API_KEY environment variable.")
        return
    
    print("\nPaste your conversation below (type 'END' on a new line when done):\n")
    
    lines = []
    while True:
        line = input()
        if line.strip().upper() == "END":
            break
        lines.append(line)
    
    raw_chat = "\n".join(lines)
    
    if not raw_chat.strip():
        print("No conversation provided. Exiting.")
        return
    
    platform = input("\nPlatform hint (linkedin/whatsapp/email/instagram) or press Enter to auto-detect: ").strip()
    
    print("\n⏳ Analyzing conversation...")
    
    result = await orchestrator.analyze_and_generate(
        raw_chat=raw_chat,
        platform_hint=platform if platform else None
    )
    
    print("\n" + format_for_display(result))


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "cli":
        # Run CLI mode
        asyncio.run(cli_mode())
    else:
        # Run API server
        import uvicorn
        uvicorn.run(app, host="0.0.0.0", port=8000)

