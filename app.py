"""
RoamWise AI Travel Planner — Flask Backend
Multi-turn conversation powered by LangGraph
"""
import os
import sys
import traceback
import uuid
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.workflow import get_travel_agent_graph
from src.llm_factory import get_provider_status, get_configured_providers, PROVIDERS
from src.agent_models import TravelAgentState
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import AIMessage

load_dotenv()

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = os.getenv("FLASK_SECRET_KEY", "roamwise-enhanced-key")
CORS(app)

checkpointer = MemorySaver()

try:
    graph = get_travel_agent_graph(checkpointer=checkpointer)
    print("✅ LangGraph workflow compiled successfully!")
except Exception as e:
    print(f"❌ Graph compilation error: {e}")
    traceback.print_exc()
    graph = None


# States where we expect user_feedback (user replied to a bot question)
WAITING_STATES = {
    "entity_identifier",      # bot asked for missing trip detail
    "transport_waiting",      # bot showed transport options, user selecting
    "decision_after_transport",   # bot asked "shall we look for accommodation?"
    "accommodation_waiting",  # bot showed accom options, user selecting
    "decision_after_accommodation",  # bot asked "shall we create itinerary?"
    "itinerary_waiting",      # bot asked for itinerary clarification
}


def empty_state() -> dict:
    return {
        "user_query": "",
        "is_followup": False,
        "regenerated_question": "",
        "current_state": "",
        "query_type": None,
        "trip_type": None,
        "trip_purpose": None,
        "number_of_travelers": None,
        "budget": None,
        "preference": None,
        "responses": {},
        "user_feedback": "",
        "reply_to_user": "",
        "email_id": None,
        "messages": []
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/health", methods=["GET"])
def health():
    configured = get_configured_providers()
    return jsonify({
        "status": "ok" if configured else "unconfigured",
        "configured_providers": configured,
        "primary_provider": configured[0] if configured else None,
        "providers": get_provider_status(),
        "graph_ready": graph is not None
    })


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Main chat endpoint.
    
    State machine for multi-turn conversation:
    - Fresh session: user_query = message, everything else empty
    - Waiting for user input (WAITING_STATES): feed message as user_feedback
    - Follow-up on completed step: treat as user_feedback for decision node
    """
    try:
        data = request.get_json() or {}
        session_id = data.get("session_id", "default")
        user_message = data.get("message", "").strip()

        if not user_message:
            return jsonify({"error": "Message required"}), 400

        if not graph:
            return jsonify({"error": "AI workflow not available. Configure at least one API key in .env"}), 503

        configured = get_configured_providers()
        if not configured:
            return jsonify({
                "error": "No AI provider configured.",
                "hint": "Add GROQ_API_KEY to your .env file. Get it free at console.groq.com"
            }), 503

        config = RunnableConfig(configurable={"thread_id": session_id})

        # ── Get current state for this session ──
        existing = None
        try:
            snapshot = graph.get_state(config)
            if snapshot and snapshot.values:
                existing = dict(snapshot.values)
        except Exception:
            pass

        # ── Build input state for this turn ──
        if existing:
            current_conv_state = existing.get("current_state", "") or ""

            if current_conv_state in WAITING_STATES:
                # Bot was waiting for user input → feed as user_feedback
                input_state = {
                    **existing,
                    "user_feedback": user_message,
                    "reply_to_user": "",
                    "user_query": existing.get("user_query", "")
                }
            elif current_conv_state in ("transport", "accommodation"):
                # Transport/accommodation just completed, decision node needs user_feedback
                input_state = {
                    **existing,
                    "user_feedback": user_message,
                    "reply_to_user": "",
                }
            elif current_conv_state in ("done", "itinerary", ""):
                # Conversation finished or fresh — start new query
                input_state = {
                    **existing,
                    "user_query": user_message,
                    "user_feedback": "",
                    "reply_to_user": "",
                    "current_state": "",     # reset so router goes to intent_validator
                    "regenerated_question": "",
                }
            else:
                # Any other state — treat as user_feedback (user replying to something)
                input_state = {
                    **existing,
                    "user_feedback": user_message,
                    "reply_to_user": "",
                }
        else:
            # Brand new session
            input_state = {**empty_state(), "user_query": user_message}

        # ── Run the graph ──
        result = graph.invoke(input_state, config=config)

        # ── Extract reply ──
        reply = result.get("reply_to_user", "")
        if not reply:
            for msg in reversed(result.get("messages", [])):
                if isinstance(msg, AIMessage) and msg.content:
                    reply = msg.content
                    break
        if not reply:
            reply = "I'm here to help plan your trip! Where would you like to go?"

        provider_id = configured[0]
        provider_info = PROVIDERS.get(provider_id, {})

        return jsonify({
            "success": True,
            "response": reply,
            "session_id": session_id,
            "provider": {
                "id": provider_id,
                "name": provider_info.get("name", provider_id),
                "emoji": provider_info.get("emoji", "🤖"),
            },
            "current_step": result.get("current_state", ""),
            "trip_info": {
                "query": result.get("regenerated_question", ""),
                "travelers": result.get("number_of_travelers"),
                "budget": result.get("budget"),
                "trip_type": result.get("trip_type"),
            }
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/plan", methods=["POST"])
def simple_plan():
    """Quick plan — builds a natural language query and runs through full workflow."""
    try:
        data = request.get_json() or {}
        destination = data.get("destination", "").strip()
        if not destination:
            return jsonify({"error": "Destination required"}), 400

        configured = get_configured_providers()
        if not configured:
            return jsonify({"error": "No AI providers configured. Add API keys to .env"}), 503

        origin = data.get("origin", "").strip()
        dates = data.get("dates", "").strip()
        budget = data.get("budget", "mid-range")
        travelers = int(data.get("travelers", 2))
        preferences = data.get("preferences", [])

        parts = [f"Plan a trip to {destination}"]
        if origin: parts.append(f"from {origin}")
        if dates: parts.append(f"for {dates}")
        if travelers > 1: parts.append(f"for {travelers} people")
        if budget and budget != "mid-range": parts.append(f"with {budget} budget")
        if preferences: parts.append(f"interests: {', '.join(preferences)}")
        query = " ".join(parts)

        session_id = f"quick_{uuid.uuid4().hex[:8]}"
        config = RunnableConfig(configurable={"thread_id": session_id})
        result = graph.invoke({**empty_state(), "user_query": query}, config=config)

        reply = result.get("reply_to_user", "")
        if not reply:
            for msg in reversed(result.get("messages", [])):
                if isinstance(msg, AIMessage) and msg.content:
                    reply = msg.content
                    break

        provider_id = configured[0]
        provider_info = PROVIDERS.get(provider_id, {})
        return jsonify({
            "success": True,
            "plan": reply or f"Switch to AI Chat to plan your {destination} trip interactively!",
            "session_id": session_id,
            "provider": {"id": provider_id, "name": provider_info.get("name"), "emoji": provider_info.get("emoji", "🤖")}
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/providers", methods=["GET"])
def list_providers():
    return jsonify({
        "providers": get_provider_status(),
        "configured": get_configured_providers(),
        "info": {
            "groq": "https://console.groq.com — FREE, fastest",
            "gemini": "https://aistudio.google.com — FREE tier",
            "cohere": "https://dashboard.cohere.com — Free trial",
            "mistral": "https://console.mistral.ai — Free experiments"
        }
    })


@app.route("/api/destinations/popular", methods=["GET"])
def popular_destinations():
    return jsonify({"destinations": [
        {"name": "Goa, India",          "emoji": "🌴", "type": "Beach & Heritage",    "highlight": "Beaches, Portuguese forts, nightlife"},
        {"name": "Bali, Indonesia",      "emoji": "🌺", "type": "Beach & Wellness",    "highlight": "Rice terraces, temples, yoga"},
        {"name": "Manali, India",        "emoji": "🏔️", "type": "Adventure",           "highlight": "Trekking, snow, paragliding"},
        {"name": "Kyoto, Japan",         "emoji": "🍵", "type": "Culture & Tradition", "highlight": "Temples, geishas, bamboo groves"},
        {"name": "Bangkok, Thailand",    "emoji": "🛺", "type": "Street Food & Culture","highlight": "Markets, temples, food"},
        {"name": "Paris, France",        "emoji": "🗼", "type": "Romance & Art",        "highlight": "Eiffel Tower, museums, cafés"},
        {"name": "Dubai, UAE",           "emoji": "🌆", "type": "Luxury & Modern",      "highlight": "Burj Khalifa, desert safari"},
        {"name": "Rajasthan, India",     "emoji": "🏰", "type": "Culture & History",   "highlight": "Forts, camel safari, palaces"},
        {"name": "Machu Picchu, Peru",   "emoji": "🏔️", "type": "Adventure",           "highlight": "Inca ruins, mountain trekking"},
        {"name": "Istanbul, Turkey",     "emoji": "🕌", "type": "East Meets West",      "highlight": "Bazaars, Hagia Sophia, Bosphorus"},
        {"name": "Lonavala, India",      "emoji": "🌧️", "type": "Weekend Getaway",     "highlight": "Waterfalls, caves, cool weather"},
        {"name": "Santorini, Greece",    "emoji": "🌊", "type": "Romance",              "highlight": "Sunsets, white houses, wine"},
    ]})


@app.route("/api/reset", methods=["POST"])
def reset_session():
    """Client should generate a new session_id to start fresh."""
    return jsonify({"success": True, "message": "Generate a new session_id on the client to reset."})


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    configured = get_configured_providers()

    print(f"""
╔══════════════════════════════════════════════════════╗
║   🌍 RoamWise AI — Travel Planner                    ║
╠══════════════════════════════════════════════════════╣
║  URL:   http://localhost:{port}                          ║
║  Providers configured: {len(configured)}                        ║
╚══════════════════════════════════════════════════════╝
""")
    if not configured:
        print("⚠️  No API keys found! Add to .env:\n")
        print("  GROQ_API_KEY=gsk_...   ← free at console.groq.com (recommended)\n")
    else:
        print(f"✅ Active: {', '.join(configured)}\n")

    app.run(debug=debug, host="0.0.0.0", port=port)
