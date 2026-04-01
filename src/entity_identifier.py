"""
Entity Identifier Agent — Collects all required travel entities one at a time.
"""
import json
import re
from datetime import datetime
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from src.prompts import SYSTEM_PROMPT_ENTITY_IDENTIFIER
from src.agent_models import TravelAgentState, TravelInquiry
from src.llm_factory import get_best_llm


def collect_missing_entities(state: TravelAgentState, config: RunnableConfig = None):
    """
    Collects missing travel entities one at a time.
    
    - If an entity is still missing: set reply_to_user (ask question), current_state="entity_identifier"
    - If all entities are collected: set reply_to_user="", current_state="transport" (triggers transport_agent)
    """
    user_feedback = (state.get("user_feedback") or "").strip()
    user_query = state.get("regenerated_question") or state.get("user_query", "")
    messages = list(state.get("messages") or [])

    # Use user_feedback as the current user input if it exists, else use the query
    current_input = user_feedback if user_feedback else user_query

    if not current_input:
        return {
            "reply_to_user": "Where would you like to travel? Tell me your destination!",
            "current_state": "entity_identifier"
        }

    agent_messages = messages.copy()
    if user_feedback:
        agent_messages.append(HumanMessage(content=user_feedback))
    elif not messages:
        agent_messages.append(HumanMessage(content=user_query))

    current_date = datetime.now().strftime("%Y-%m-%d")
    query_type = state.get("query_type", "trip_planning") or "trip_planning"
    trip_type = state.get("trip_type", "") or ""
    trip_purpose = state.get("trip_purpose", "") or ""

    formatted_prompt = SYSTEM_PROMPT_ENTITY_IDENTIFIER.format(
        current_date=current_date,
        query_type=query_type,
        trip_type=trip_type,
        trip_purpose=trip_purpose,
        user_query=current_input
    )
    system_prompt = formatted_prompt + "\n\nRespond ONLY with valid JSON."

    try:
        llm, _ = get_best_llm(temperature=0.3)
        messages_for_llm = [{"role": "system", "content": system_prompt}] + [
            {"role": "user" if isinstance(m, HumanMessage) else "assistant", "content": m.content}
            for m in agent_messages
        ]
        response = llm.invoke(messages_for_llm)
        text = response.content if hasattr(response, "content") else str(response)
        match = re.search(r'\{[\s\S]*\}', text)
        result_json = json.loads(match.group()) if match else json.loads(text)
        inquiry_result = TravelInquiry(**result_json)
    except Exception as e:
        print(f"[Entity Identifier] Error: {e}")
        inquiry_result = TravelInquiry(
            reply_to_user="How many people are traveling and what's your approximate budget?",
            regenerated_question="",
            reasoning="Error fallback"
        )

    # Preserve any entities already known
    travelers = inquiry_result.number_of_travelers or state.get("number_of_travelers")
    budget = inquiry_result.budget or state.get("budget")
    preference = inquiry_result.preference or state.get("preference")
    regen = inquiry_result.regenerated_question or state.get("regenerated_question", "")

    if inquiry_result.reply_to_user:
        # Still collecting — ask next question
        agent_messages.append(AIMessage(content=inquiry_result.reply_to_user))
        return {
            "current_state": "entity_identifier",
            "reply_to_user": inquiry_result.reply_to_user,
            "regenerated_question": regen,
            "messages": agent_messages,
            "user_feedback": "",
            "number_of_travelers": travelers,
            "budget": budget,
            "preference": preference,
        }

    # All entities collected — set current_state="transport" so router goes to transport_agent
    print(f"[Entity Identifier] All entities collected: travelers={travelers}, budget={budget}, preference={preference}")
    return {
        "reply_to_user": "",
        "number_of_travelers": travelers,
        "budget": budget,
        "preference": preference,
        "current_state": "transport",
        "regenerated_question": regen,
        "messages": agent_messages,
        "user_feedback": ""
    }
