"""
Decision Node — Asks confirmation between workflow steps, routes to next agent.
"""
import json
import re
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from src.agent_models import TravelAgentState, NextStep
from src.prompts import CONFIRMATION_PROMPT
from src.llm_factory import get_best_llm


def decide_next_step(state: TravelAgentState, config: RunnableConfig = None):
    """
    Called after transport or accommodation completes.
    Two modes:
      1. user_feedback is empty  → ask confirmation question, set reply_to_user, END
      2. user_feedback has value → parse yes/no, update current_state to next stage, clear reply
    """
    current_state = state.get("current_state", "")
    messages = list(state.get("messages") or [])
    user_feedback = (state.get("user_feedback") or "").strip()
    agent_messages = messages.copy()

    # ── Determine which stage just completed ──
    # transport / transport_waiting  → ask about accommodation
    # decision_after_transport       → user just answered, parse it
    # accommodation / accommodation_waiting → ask about itinerary
    # decision_after_accommodation   → user just answered, parse it

    if current_state in ("transport", "transport_waiting"):
        if not user_feedback:
            # Ask user if they want accommodation
            question = "Great! Transportation is all sorted ✈️\n\nShall we now look for accommodation options that fit your budget? (yes/no)"
            agent_messages.append(AIMessage(content=question))
            return {
                "reply_to_user": question,
                "messages": agent_messages,
                "user_feedback": "",
                "current_state": "decision_after_transport"
            }

    if current_state == "decision_after_transport":
        # Parse yes/no
        confirmed = _parse_confirmation(user_feedback, agent_messages)
        if confirmed:
            return {
                "reply_to_user": "",
                "messages": agent_messages,
                "user_feedback": "",
                "current_state": "accommodation"   # → will route to accommodation_agent
            }
        else:
            farewell = "No problem! Here's a summary of what we've planned so far:\n\n" + \
                       _build_summary(state) + "\n\nFeel free to ask if you need anything else. Have a great trip! 🌍"
            agent_messages.append(AIMessage(content=farewell))
            return {"reply_to_user": farewell, "messages": agent_messages, "user_feedback": "", "current_state": "done"}

    if current_state in ("accommodation", "accommodation_waiting"):
        if not user_feedback:
            question = "Perfect! Accommodation is all set 🏨\n\nWould you like me to create a detailed day-by-day itinerary for your trip? (yes/no)"
            agent_messages.append(AIMessage(content=question))
            return {
                "reply_to_user": question,
                "messages": agent_messages,
                "user_feedback": "",
                "current_state": "decision_after_accommodation"
            }

    if current_state == "decision_after_accommodation":
        confirmed = _parse_confirmation(user_feedback, agent_messages)
        if confirmed:
            return {
                "reply_to_user": "",
                "messages": agent_messages,
                "user_feedback": "",
                "current_state": "itinerary"   # → will route to itinerary_agent
            }
        else:
            farewell = "No problem! Here's your travel plan so far:\n\n" + \
                       _build_summary(state) + "\n\nHave a wonderful trip! 🌍✈️"
            agent_messages.append(AIMessage(content=farewell))
            return {"reply_to_user": farewell, "messages": agent_messages, "user_feedback": "", "current_state": "done"}

    # Fallback
    farewell = "Your travel planning is complete! Have a wonderful trip! 🌍✈️"
    agent_messages.append(AIMessage(content=farewell))
    return {"reply_to_user": farewell, "messages": agent_messages, "user_feedback": "", "current_state": "done"}


def _parse_confirmation(user_feedback: str, agent_messages: list) -> bool:
    """Use LLM to determine if user said yes or no."""
    if not user_feedback:
        return True  # default yes

    # Quick keyword check first
    lower = user_feedback.lower().strip()
    yes_words = ["yes", "yeah", "yep", "sure", "ok", "okay", "go ahead", "proceed",
                 "please", "absolutely", "definitely", "of course", "yup", "ya", "y",
                 "please do", "do it", "create", "make", "build", "show", "want"]
    no_words = ["no", "nope", "don't", "stop", "cancel", "skip", "end", "quit", "nah", "n"]

    for w in yes_words:
        if w in lower:
            return True
    for w in no_words:
        if w in lower:
            return False

    # Use LLM for ambiguous responses
    system_prompt = CONFIRMATION_PROMPT + "\n\nRespond ONLY with valid JSON."
    try:
        llm, _ = get_best_llm(temperature=0.1)
        messages_for_llm = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_feedback}
        ]
        response = llm.invoke(messages_for_llm)
        response_text = response.content if hasattr(response, "content") else str(response)
        json_match = re.search(r'\{[\s\S]*\}', response_text)
        result_json = json.loads(json_match.group()) if json_match else json.loads(response_text)
        decision = NextStep(**result_json)
        return decision.user_confirmation
    except Exception as e:
        print(f"[Decision] Parse error: {e}, defaulting to yes")
        return True


def _build_summary(state: TravelAgentState) -> str:
    """Build a brief summary of what has been planned."""
    responses = state.get("responses") or {}
    lines = []
    if responses.get("transport_details"):
        lines.append(f"✈️ **Transport:** {responses['transport_details'][:200]}")
    if responses.get("accommodation_details"):
        lines.append(f"🏨 **Accommodation:** {responses['accommodation_details'][:200]}")
    if responses.get("itinerary_details"):
        lines.append(f"📋 **Itinerary:** {responses['itinerary_details'][:300]}")
    return "\n".join(lines) if lines else "Trip details collected."
