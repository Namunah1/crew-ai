# 🌍 RoamWise AI — Advanced Travel Planner

**An intelligent multi-agent travel planning system powered by FREE AI providers**

Built with LangGraph, Free AI APIs (Groq, Gemini, Cohere, Mistral), and DuckDuckGo search — no expensive APIs, no credit cards needed!

## ✨ Features

### 🤖 Advanced Multi-Agent Workflow
- **Intent Validator**: Classifies user queries (travel, chit-chat, out-of-context)
- **Query Analyzer**: Extracts query type, trip type, and travel purpose
- **Entity Identifier**: Intelligently collects missing travel details with smart asking
- **Transport Agent**: Finds optimal transportation options with real-time search
- **Accommodation Agent**: Discovers suitable lodging with budget considerations
- **Itinerary Agent**: Creates detailed day-by-day travel plans
- **Decision Node**: Handles user confirmations and workflow routing

### 💰 100% FREE
- **Groq** (Llama 3.3 70B) — Fastest & Most Reliable
- **Google Gemini** — Quality responses, free tier
- **Cohere Command-R** — Stable and capable
- **Mistral AI** — Alternative option
- **DuckDuckGo Search** — No API key needed, completely free
- **Automatic Fallback** — System switches providers if one fails

### 🔄 Stateful Conversations
- In-memory checkpointing for multi-turn interactions
- Conversation history preservation
- Smart entity tracking across conversation

### 📱 Modern Web Interface
- Beautiful, responsive UI
- Tab-based navigation (Planner, Chat, Providers)
- Real-time provider status
- Interactive form with smart inputs

### 🛠️ Extensible Architecture
- Modular agent design
- Easy to add new agents or tools
- Clean separation of concerns
- LangGraph-based workflow

## 🚀 Quick Start

### 1. Clone & Setup

```bash
# Create directory
mkdir roamwise && cd roamwise

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Get FREE API Keys (Takes 2 minutes!)

#### 🚀 Groq (Recommended)
1. Go to https://console.groq.com
2. Sign up with Google/GitHub
3. Create API key
4. Copy key to .env

#### 🔮 Google Gemini
1. Go to https://aistudio.google.com
2. Click "Get API Key"
3. Create API key
4. Copy key to .env

#### 🦜 Cohere
1. Go to https://dashboard.cohere.com
2. Sign up
3. Create API key
4. Copy key to .env

#### 🌟 Mistral
1. Go to https://console.mistral.ai
2. Sign up
3. Create API key
4. Copy key to .env

### 3. Configure Environment

```bash
# Copy example configuration
cp .env.example .env

# Edit .env and add your API keys
# At minimum, add GROQ_API_KEY or GOOGLE_API_KEY
nano .env  # or use your favorite editor
```

### 4. Run the Application

```bash
# Start Flask server
python app.py

# Open browser to http://localhost:5000
# Start planning your trips! 🎉
```

## 📋 Usage Guide

### Via Web Interface
1. **Planner Tab**: Use the form for quick recommendations
2. **AI Chat Tab**: Engage in natural conversation about your trip
3. **Providers Tab**: See which AI providers are active

### Via Chat (Recommended)
Try prompts like:
- "Plan a 5-day trip to Goa from Mumbai"
- "Best places to visit in December"
- "What's a good family trip destination?"
- "Help me plan weekend getaway from Bangalore"

### Workflow Example
1. **User Query**: "Plan a trip to Bali for 2 people"
2. **Intent Validator**: Confirms it's a travel query
3. **Query Analyzer**: Identifies trip_planning type, within_country_trip, relaxation
4. **Entity Identifier**: Asks for missing info (dates, origin, budget, preferences)
5. **Transport Agent**: Searches and recommends flights
6. **Decision**: Asks "Shall we look for accommodation?"
7. **Accommodation Agent**: Finds hotels matching budget
8. **Decision**: Asks "Ready for itinerary?"
9. **Itinerary Agent**: Creates day-by-day plan
10. **Complete**: All travel details ready!

## 🏗️ Architecture

### System Design
```
User Input
   ↓
[Intent Validator] → Non-travel? → End
   ↓
[Query Analyzer] → Classify type, purpose
   ↓
[Entity Identifier] → Collect missing details
   ↓
[Transport Agent] → Search & recommend transport
   ↓
[Decision Node] → Proceed to accommodation?
   ↓
[Accommodation Agent] → Find suitable stays
   ↓
[Decision Node] → Create itinerary?
   ↓
[Itinerary Agent] → Generate day-by-day plan
   ↓
Complete Travel Plan!
```

### File Structure
```
roamwise/
├── app.py                 # Flask main application
├── requirements.txt       # Python dependencies
├── .env.example          # Configuration template
├── .env                  # Your API keys (don't commit!)
├── templates/
│   └── index.html        # Web interface
├── static/
│   ├── css/style.css     # Styling
│   └── js/app.js         # Frontend logic
└── src/                  # Backend modules
    ├── prompts.py        # System prompts for agents
    ├── agent_models.py   # Pydantic data models
    ├── custom_tools.py   # Search & calculator tools
    ├── llm_factory.py    # Free LLM provider management
    ├── validators.py     # Intent validation agent
    ├── query_analyzer.py # Query classification agent
    ├── entity_identifier.py # Entity collection agent
    ├── agents.py         # Transport, accommodation, itinerary agents
    ├── decision.py       # Decision routing node
    └── workflow.py       # LangGraph workflow definition
```

## 🔧 Key Components

### 1. LLM Factory (`src/llm_factory.py`)
Manages free AI provider selection with automatic fallback:
- Tries Groq first (fastest)
- Falls back to Gemini, Cohere, Mistral
- Raises helpful error if none configured

### 2. Agent Models (`src/agent_models.py`)
Pydantic models for structured outputs:
- TravelIntent, UserIntent, TravelInquiry
- TransportDetails, AccommodationDetails
- ItineraryDetails, EmailContent
- Complete workflow state management

### 3. Custom Tools (`src/custom_tools.py`)
- `web_search`: Free DuckDuckGo search
- `calculator`: Budget & cost calculations
- `transport_search`: Flight/train/bus search
- `accommodation_search`: Hotel/resort search
- `attraction_search`: Things to do search
- `restaurant_search`: Dining recommendations

### 4. Workflow (`src/workflow.py`)
LangGraph-based state machine:
- 7 agent nodes
- 6 decision nodes
- Automatic routing based on conditions
- Multi-turn conversation support

## 🎯 Agent Details

### Intent Validator
**Purpose**: Route travel vs non-travel queries
- Classifies: travel, chit-chat, out-of-context
- Detects follow-ups
- Regenerates questions with full context

### Query Analyzer
**Purpose**: Classify query type and trip characteristics
- Query types: trip_planning, informational, specific_service
- Trip types: weekend_trip, within_country, across_country
- Trip purposes: adventure, relaxation, business, cultural, etc.

### Entity Identifier
**Purpose**: Collect all required travel information
- Asks for ONE missing entity at a time
- Validates destination and budget with web search
- Regenerates complete query when done
- Smart handling of pronouns and references

### Transport Agent
**Purpose**: Find transportation options
- Searches flights, trains, buses, cabs
- Presents 3-4 options with trade-offs
- Provides booking links
- Handles user selection

### Accommodation Agent
**Purpose**: Find suitable lodging
- Searches hotels, resorts, homestays
- Filters by budget and preferences
- Shows multiple options
- Handles preferences and special requirements

### Itinerary Agent
**Purpose**: Create detailed travel plan
- Day-by-day breakdown
- Time-specific activities
- Local attractions and restaurants
- Budget estimates
- Practical tips and recommendations

### Decision Node
**Purpose**: Guide workflow progression
- Asks for user confirmation
- Analyzes yes/no responses
- Routes to next agent or ends flow
- Handles refusals gracefully

## 🛠️ Customization

### Add a New Agent
1. Create agent function in `src/agents.py`
2. Add agent node to workflow graph
3. Add routing logic for navigation
4. Test with sample queries

### Modify System Prompts
Edit `src/prompts.py` to customize agent behavior:
- Change tone and personality
- Adjust extraction rules
- Modify validation criteria

### Add Tools
Create new @tool decorated functions in `src/custom_tools.py`:
```python
@tool("my_tool")
def my_tool(param: str) -> str:
    """Tool description for LLM"""
    # Implementation
    return result
```

## 📊 Monitoring & Debugging

### Check Provider Status
```bash
curl http://localhost:5000/api/health
```

Response shows:
- Configured providers
- System status
- Workflow readiness

### View Logs
Application prints:
- Which provider is active
- Agent execution flow
- Error messages
- State transitions

### Debug State
Add print statements in agent functions to see:
- Current state values
- Messages in conversation
- Entity extraction results
- Decision logic

## 🚨 Troubleshooting

### "No free AI providers configured"
**Solution**: Add at least one API key to `.env` file

### "API key not valid"
**Check**:
- Key is correctly copied (no extra spaces)
- Using correct environment variable name
- API key is active in provider dashboard

### Agent timeouts
**Solutions**:
- Simplify your query
- Check internet connection
- Reduce search complexity
- System will retry automatically

### Out of credits
**For free tiers**:
- Groq: Extremely generous, unlikely to run out
- Gemini: Google's free tier is robust
- Cohere: Free trial credits renew
- Mistral: Good free experiment tier

## 🔐 Security Notes

### API Keys
- **.env is gitignore protected** - never commit!
- Store API keys securely
- Use environment variables in production
- Rotate keys periodically

### Data Privacy
- No data sent to external services except:
  - AI provider APIs (for LLM processing)
  - DuckDuckGo (for web search)
- Conversations stored locally in memory
- Use `.env.example` as template, add to `.gitignore`

## 📈 Performance Tips

### Optimize for Speed
1. Use Groq (10-20x faster than alternatives)
2. Set lower temperature for faster responses
3. Use caching for repeated searches
4. Reduce max_results in searches

### Reduce Token Usage
1. Keep conversation history clean
2. Summarize long responses
3. Use specific, detailed prompts
4. Avoid repetitive queries

## 🔄 Workflow Examples

### Example 1: Family Trip Planning
```
User: "Plan a 4-day family trip to Goa"
→ Validator: Travel query ✓
→ Analyzer: family_trip, relaxation, within_country
→ Entity Identifier: Asks for origin, dates, budget
→ Transport: Searches family-friendly flights
→ Accommodation: Finds family-suitable hotels
→ Itinerary: Creates kid-friendly activities
→ Complete with restaurants and safety tips
```

### Example 2: Business Travel
```
User: "Business trip to Mumbai for conference"
→ Validator: Travel query ✓
→ Analyzer: business_trip, across_country
→ Entity Identifier: Asks for dates, budget
→ Transport: Prioritizes direct flights, business class
→ Accommodation: Business hotels near conference
→ Itinerary: Focuses on meeting time, restaurants
→ Efficiency-focused recommendations
```

### Example 3: Adventure Trip
```
User: "Adventure getaway, thinking about trekking"
→ Validator: Travel query ✓
→ Analyzer: adventure, possibly across_country
→ Entity Identifier: Asks destination, dates, fitness level
→ Transport: Adventure-friendly routes
→ Accommodation: Lodges near trekking, budget options
→ Itinerary: Detailed trek schedules, safety info
→ Weather updates, gear recommendations
```

## 📚 API Reference

### REST Endpoints

#### Health Check
```
GET /api/health
```
Returns provider status and system health

#### Simple Plan
```
POST /api/plan
Body: {
  "destination": "Goa",
  "origin": "Mumbai",
  "dates": "Dec 15-20",
  "budget": "mid-range",
  "travelers": 2,
  "preferences": ["beach", "relaxation"]
}
```

#### Advanced Chat
```
POST /api/chat
Body: {
  "session_id": "user123",
  "message": "Plan a trip to Bali"
}
```

#### Provider Info
```
GET /api/providers
```
Lists all configured providers

#### Popular Destinations
```
GET /api/destinations/popular
```
Returns curated destination list

## 🤝 Contributing

Contributions welcome! Areas for enhancement:
- Additional agents (cost calculator, visa info, travel insurance)
- More tools (weather API, currency converter, Google Maps)
- Enhanced UI/UX
- Mobile app version
- PDF/Email export
- Database persistence
- User accounts & trip history

## 📝 License

MIT License - Feel free to use, modify, and distribute!

## 🙏 Acknowledgments

- **LangChain** - AI framework
- **LangGraph** - Agent orchestration
- **Groq** - Fastest free LLM
- **Google Gemini** - Quality alternative
- **DuckDuckGo** - Privacy-respecting search
- **Flask** - Web framework

## 📞 Support

For issues, questions, or suggestions:
1. Check the troubleshooting section
2. Review agent logs for errors
3. Verify API keys are correct
4. Try with a different provider

## 🚀 Future Roadmap

- [ ] Multi-language support
- [ ] Real-time collaboration
- [ ] Trip cost tracking
- [ ] Travel document checklist
- [ ] Integration with booking sites
- [ ] Mobile app (React Native)
- [ ] Advanced analytics
- [ ] AI-powered photo suggestions
- [ ] Group trip coordination
- [ ] Real-time itinerary adjustments

---

**Happy traveling! 🌍✈️🏖️**

Built with ❤️ using free AI & open-source tools
