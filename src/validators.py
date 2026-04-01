"""
Validator Agent — Classifies user query intent
"""
import json
import re
from datetime import datetime
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from src.prompts import SYSTEM_PROMPT_VALIDATOR
from src.agent_models import TravelAgentState, UserIntent
from src.llm_factory import get_best_llm


def validate_intent(state: TravelAgentState, config: RunnableConfig = None):
    """
    Validates user query intent — first node in workflow.
    Returns updated state dict (no Command, no async, no interrupt).
    """
    user_query = state.get("user_feedback") or state.get("user_query", "")
    messages = list(state.get("messages") or [])

    if not user_query:
        return {"reply_to_user": "Hello! I'm RoamWise, your AI travel planner. Where would you like to go?",
                "regenerated_question": "", "is_followup": False, "user_feedback": "", "messages": messages}

    # Build message history for LLM
    agent_messages = messages.copy()
    agent_messages.append(HumanMessage(content=user_query))

    current_date = datetime.now().strftime("%Y-%m-%d")
    system_prompt = SYSTEM_PROMPT_VALIDATOR.format(current_date=current_date) + "\n\nRespond ONLY with valid JSON."

    try:
        llm, provider = get_best_llm(temperature=0.2)
        messages_for_llm = [{"role": "system", "content": system_prompt}] + [
            {"role": "user" if isinstance(m, HumanMessage) else "assistant", "content": m.content}
            for m in agent_messages
        ]
        response = llm.invoke(messages_for_llm)
        response_text = response.content if hasattr(response, "content") else str(response)

        json_match = re.search(r'\{[\s\S]*\}', response_text)
        result_json = json.loads(json_match.group()) if json_match else json.loads(response_text)
        inquiry_result = UserIntent(**result_json)
    except Exception as e:
        print(f"[Validator] Error: {e}")
        inquiry_result = UserIntent(
            inquiry_type="travel",
            reply_to_user="",
            is_followup=False,
            regenerated_question=user_query,
            reasoning="Fallback to travel"
        )

    if inquiry_result.inquiry_type != "travel":
        reply = inquiry_result.reply_to_user or "I'm a travel planner — ask me to help plan a trip!"
        agent_messages.append(AIMessage(content=reply))
        return {
            "reply_to_user": reply,
            "is_followup": inquiry_result.is_followup,
            "regenerated_question": "",
            "messages": agent_messages,
            "user_feedback": ""
        }

    # Travel query — clear reply_to_user so routing proceeds
    return {
        "reply_to_user": "",
        "is_followup": inquiry_result.is_followup,
        "regenerated_question": inquiry_result.regenerated_question or user_query,
        "messages": agent_messages,
        "user_feedback": ""
    }
