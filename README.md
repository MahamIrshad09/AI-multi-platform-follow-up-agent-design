# 🤖 AI Multi-Platform Follow-Up Agent

An intelligent sales follow-up agent that analyzes conversations from LinkedIn, WhatsApp, Email, and Instagram, then generates human-like follow-up messages.

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green)
![Gemini](https://img.shields.io/badge/Gemini-FREE-brightgreen)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4-orange)

## 🎯 Problem It Solves

Sales and marketing teams lose deals because they:
- Forget to follow up at the right time
- Send generic, template-based messages that feel robotic
- Can't scale personalized outreach across platforms
- Don't track follow-up attempts properly

## ✨ Features

- **🔍 Conversation Parsing** - Automatically detects platform and extracts structured data from pasted chats
- **🎯 Intent Analysis** - Identifies lead interest level, buying signals, objections, and ghosting patterns
- **📊 Smart Decisions** - Classifies leads and recommends optimal follow-up timing and strategy
- **✍️ Human-Like Messages** - Generates natural, non-spammy follow-up messages (2-3 sentences max)
- **📝 Memory & Logging** - Tracks all attempts, prevents repetition, enforces limits
- **🌐 Platform-Aware** - Adjusts tone for LinkedIn (professional), WhatsApp (friendly), Email (formal), Instagram (casual)

## 🏗️ Architecture

```
┌─────────────────┐
│   Paste Chat    │
└────────┬────────┘
         ▼
┌─────────────────┐
│  Parser Agent   │ → Extracts messages, timestamps, platform
└────────┬────────┘
         ▼
┌─────────────────┐
│  Intent Agent   │ → Analyzes interest, objections, ghosting
└────────┬────────┘
         ▼
┌─────────────────┐
│ Decision Agent  │ → Recommends action and timing
└────────┬────────┘
         ▼
┌─────────────────┐
│ Message Agent   │ → Generates human-like follow-up
└────────┬────────┘
         ▼
┌─────────────────┐
│  JSON Storage   │ → Logs everything for tracking
└─────────────────┘
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd ai-followup-agent
pip install -r requirements.txt
```

### 2. Set Up API Key

**Option A: Google Gemini (FREE!)** - Recommended
```bash
# Get your FREE key at: https://aistudio.google.com/app/apikey

# Windows PowerShell
$env:GEMINI_API_KEY = "your-gemini-key"

# Linux/Mac
export GEMINI_API_KEY="your-gemini-key"
```

**Option B: OpenAI (Paid)**
```bash
# Windows PowerShell
$env:OPENAI_API_KEY = "your-openai-key"

# Linux/Mac
export OPENAI_API_KEY="your-openai-key"
```

The system auto-detects which provider to use based on available API keys.

### 3. Run the Server

```bash
python main.py
```

The API will be available at `http://localhost:8000`

### 4. Try the API

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "raw_chat": "John Smith • VP at TechCorp\n\nYou: Hi John, interested in a demo?\nJohn: Sounds good, let me check my calendar.\n(No response)",
    "platform_hint": "linkedin"
  }'
```

## 📚 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/analyze` | POST | Full analysis pipeline |
| `/quick-reply` | POST | Fast reply suggestion |
| `/leads` | GET | List all tracked leads |
| `/leads/{id}` | GET | Get specific lead details |
| `/leads/{id}/history` | GET | Get follow-up history |
| `/leads/status/{status}` | GET | Filter leads by status |
| `/needs-followup` | GET | Leads needing attention |

## 📁 Project Structure

```
ai-followup-agent/
├── main.py                    # FastAPI app & orchestrator
├── config.py                  # Configuration & constants
├── requirements.txt
├── README.md
│
├── agents/                    # AI Agents
│   ├── base_agent.py         # Abstract base class
│   ├── parser_agent.py       # Conversation parsing
│   ├── intent_agent.py       # Intent analysis
│   ├── decision_agent.py     # Follow-up decisions
│   └── message_agent.py      # Message generation
│
├── models/                    # Data models
│   ├── conversation.py
│   ├── lead.py
│   └── followup.py
│
├── prompts/                   # Agent prompts
│   ├── parser_prompts.py
│   ├── intent_prompts.py
│   ├── decision_prompts.py
│   └── message_prompts.py
│
├── storage/                   # Persistence
│   ├── json_store.py
│   └── data/                  # JSON data files
│
├── utils/                     # Utilities
│   ├── llm_client.py         # OpenAI wrapper
│   └── helpers.py            # Helper functions
│
└── tests/                     # Test suite
    ├── test_agents.py
    └── sample_chats/          # Sample conversations
```

## 🔧 Configuration

Edit `config.py` to customize:

```python
# Max follow-up attempts before stopping
MAX_FOLLOWUP_ATTEMPTS = 4

# Platform-specific settings
PLATFORM_SETTINGS = {
    Platform.LINKEDIN: PlatformConfig(
        tone="professional",
        max_length=300,
        style_notes="Business-focused, no emojis"
    ),
    # ... more platforms
}
```

## 📊 Lead Status Classification

| Status | Days Since Response | Action |
|--------|-------------------|--------|
| **Active** | 0-2 days | Quick follow-up |
| **Warm Stalled** | 2-5 days | Value-add message |
| **Cold Stalled** | 5-14 days | Pattern interrupt |
| **Dead** | 14+ days | Stop outreach |

## 💬 Example Output

**Input (LinkedIn chat):**
```
John Smith: Sounds interesting. Let me check with my team.
(No response for 7 days)
```

**Output:**
```json
{
  "intent_analysis": {
    "intent": "unsure",
    "ghosting_detected": true,
    "ghosting_trigger": "Stalled after mentioning team check"
  },
  "decision": {
    "lead_status": "cold_stalled",
    "recommended_goal": "provide_value",
    "follow_up_recommended": true
  },
  "generated_message": {
    "message": "John, came across a case study on APAC ops scaling that reminded me of your situation. Happy to share if useful.",
    "strategy_used": "value_drop"
  }
}
```

## 🧪 Testing

```bash
# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html
```

## 🔒 Privacy & Security

- No direct platform API integrations
- All data stored locally in JSON files
- Human approval required before sending
- No messages sent automatically

## 🛣️ Roadmap

- [ ] Web UI dashboard
- [ ] Scheduled follow-up reminders
- [ ] Multi-language support
- [ ] Chrome extension for quick paste
- [ ] CRM integrations (HubSpot, Salesforce)
- [ ] Team collaboration features

## 📄 License

MIT License - feel free to use and modify!

---

Built with ❤️ for sales teams who want to follow up smarter, not harder.

