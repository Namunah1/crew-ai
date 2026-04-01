"""
Transport, Accommodation, and Itinerary Agents
All sync, no interrupt, use correct current_state values for routing.
"""
import json
import re
from datetime import datetime
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from src.agent_models import TravelAgentState, TransportDetails, AccommodationDetails, ItineraryDetails
from src.custom_tools import transport_search_raw, accommodation_search_raw, web_search_raw
from src.llm_factory import get_best_llm
from src.prompts import (
    SYSTEM_PROMPT_TRANSPORT_AGENT,
    SYSTEM_PROMPT_ACCOMMODATION_AGENT,
    SYSTEM_PROMPT_FOR_ITINERARY_AGENT
)


def _call_llm_json(system_prompt: str, agent_messages: list, llm, model_class, fallback: dict):
    """Call LLM and parse JSON response into model_class instance."""
    try:
        messages_for_llm = [{"role": "system", "content": system_prompt}] + [
            {"role": "user" if isinstance(m, HumanMessage) else "assistant", "content": m.content}
            for m in agent_messages
        ]
        response = llm.invoke(messages_for_llm)
        text = response.content if hasattr(response, "content") else str(response)
        match = re.search(r'\{[\s\S]*\}', text)
        data = json.loads(match.group()) if match else json.loads(text)
        return model_class(**data)
    except Exception as e:
        print(f"[Agent LLM] Error: {e}")
        return model_class(**fallback)


def get_transport_details(state: TravelAgentState, config: RunnableConfig = None):
    """
    Transport agent.
    - First call: present options, ask user to pick → set current_state="transport_waiting"
    - Second call (user_feedback has selection): confirm and proceed → set current_state="transport"
    """
    user_feedback = (state.get("user_feedback") or "").strip()
    user_query = state.get("regenerated_question") or state.get("user_query", "")
    messages = list(state.get("messages") or [])
    trip_type = state.get("trip_type", "") or ""
    current_date = datetime.now().strftime("%Y-%m-%d")

    agent_messages = messages.copy()
    if user_feedback:
        agent_messages.append(HumanMessage(content=user_feedback))

    search_results = transport_search_raw(user_query)

    formatted_prompt = SYSTEM_PROMPT_TRANSPORT_AGENT.format(
        trip_type=trip_type, current_date=current_date, user_query=user_query
    )
    system_prompt = (formatted_prompt
                     + f"\n\nSearch Results:\n{search_results}"
                     + "\n\nRespond ONLY with valid JSON.")

    llm, _ = get_best_llm(temperature=0.4)
    result = _call_llm_json(system_prompt, agent_messages, llm, TransportDetails, {
        "reasoning": "Fallback",
        "recommended_transport_details": "Local transport options available.",
        "reply_to_user": (
            "Here are transport options for your trip:\n\n"
            "1. 🚌 Bus — most budget-friendly\n"
            "2. 🚂 Train — comfortable and scenic\n"
            "3. ✈️ Flight — fastest option\n\n"
            "Which option would you prefer?"
        )
    })

    existing_responses = dict(state.get("responses") or {})

    if result.reply_to_user:
        # Show options, wait for user selection
        agent_messages.append(AIMessage(content=result.reply_to_user))
        existing_responses["transport_details"] = result.recommended_transport_details or ""
        return {
            "reply_to_user": result.reply_to_user,
            "responses": existing_responses,
            "messages": agent_messages,
            "user_feedback": "",
            "current_state": "transport_waiting"
        }

    # Transport confirmed / user selected — proceed to decision
    existing_responses["transport_details"] = result.recommended_transport_details or ""
    return {
        "reply_to_user": "",
        "responses": existing_responses,
        "messages": agent_messages,
        "user_feedback": "",
        "current_state": "transport"
    }


def get_accommodation_details(state: TravelAgentState, config: RunnableConfig = None):
    """
    Accommodation agent.
    - First call: present options → current_state="accommodation_waiting"
    - Second call (user_feedback has selection): confirm → current_state="accommodation"
    """
    user_feedback = (state.get("user_feedback") or "").strip()
    user_query = state.get("regenerated_question") or state.get("user_query", "")
    messages = list(state.get("messages") or [])
    trip_purpose = state.get("trip_purpose", "") or ""
    current_date = datetime.now().strftime("%Y-%m-%d")

    agent_messages = messages.copy()
    if user_feedback:
        agent_messages.append(HumanMessage(content=user_feedback))

    search_results = accommodation_search_raw(user_query)

    formatted_prompt = SYSTEM_PROMPT_ACCOMMODATION_AGENT.format(
        trip_purpose=trip_purpose, current_date=current_date, user_query=user_query
    )
    system_prompt = (formatted_prompt
                     + f"\n\nSearch Results:\n{search_results}"
                     + "\n\nRespond ONLY with valid JSON.")

    llm, _ = get_best_llm(temperature=0.4)
    result = _call_llm_json(system_prompt, agent_messages, llm, AccommodationDetails, {
        "reasoning": "Fallback",
        "recommended_accommodation_details": "Mid-range hotels recommended.",
        "reply_to_user": (
            "Here are accommodation options:\n\n"
            "1. 💎 Luxury Hotel — premium amenities\n"
            "2. 🏨 Mid-range Hotel — great value\n"
            "3. 🏠 Budget Guesthouse — most affordable\n\n"
            "Which type suits you?"
        )
    })

    existing_responses = dict(state.get("responses") or {})

    if result.reply_to_user:
        agent_messages.append(AIMessage(content=result.reply_to_user))
        existing_responses["accommodation_details"] = result.recommended_accommodation_details or ""
        return {
            "reply_to_user": result.reply_to_user,
            "responses": existing_responses,
            "messages": agent_messages,
            "user_feedback": "",
            "current_state": "accommodation_waiting"
        }

    existing_responses["accommodation_details"] = result.recommended_accommodation_details or ""
    return {
        "reply_to_user": "",
        "responses": existing_responses,
        "messages": agent_messages,
        "user_feedback": "",
        "current_state": "accommodation"
    }


def create_itinerary(state: TravelAgentState, config: RunnableConfig = None):
    """
    Itinerary agent — final step, generates the complete day-by-day plan.
    Sets current_state="itinerary" when done.
    """
    user_query = state.get("regenerated_question") or state.get("user_query", "")
    messages = list(state.get("messages") or [])
    trip_type = state.get("trip_type", "") or ""
    trip_purpose = state.get("trip_purpose", "") or ""
    responses = dict(state.get("responses") or {})
    current_date = datetime.now().strftime("%Y-%m-%d")

    agent_messages = messages.copy()

    transport = responses.get("transport_details", "Not specified")
    accommodation = responses.get("accommodation_details", "Not specified")
    responses_text = f"Transport: {transport}\nAccommodation: {accommodation}"

    search_results = web_search_raw(f"best things to do itinerary {user_query}")

    formatted_prompt = SYSTEM_PROMPT_FOR_ITINERARY_AGENT.format(
        trip_type=trip_type, trip_purpose=trip_purpose,
        current_date=current_date, user_query=user_query, responses=responses_text
    )
    system_prompt = (formatted_prompt
                     + f"\n\nSearch Results:\n{search_results}"
                     + "\n\nRespond ONLY with valid JSON. Make reply_to_user empty (just set recommended_itinerary_details).")

    llm, _ = get_best_llm(temperature=0.5)
    result = _call_llm_json(system_prompt, agent_messages, llm, ItineraryDetails, {
        "reasoning": "Fallback itinerary",
        "recommended_itinerary_details": "Day 1: Arrival & check-in\nDay 2: Sightseeing\nDay 3: Local experiences\nLast Day: Departure",
        "reply_to_user": ""
    })

    # Build final reply with full itinerary
    itinerary_text = result.recommended_itinerary_details or ""
    final_reply = (
        "🗺️ **Your Complete Travel Itinerary is Ready!**\n\n"
        f"{itinerary_text}\n\n"
        "---\n"
        f"✈️ **Transport:** {transport}\n"
        f"🏨 **Accommodation:** {accommodation}\n\n"
        "Have a wonderful trip! 🌍✈️ Feel free to ask if you need any changes or have questions."
    )
    agent_messages.append(AIMessage(content=final_reply))

    responses["itinerary_details"] = itinerary_text
    return {
        "reply_to_user": final_reply,
        "responses": responses,
        "messages": agent_messages,
        "user_feedback": "",
        "current_state": "itinerary"
    }
