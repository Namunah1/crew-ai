"""
Query Analyzer Agent — Classifies query, trip type, and purpose
"""
import json
import re
from langchain_core.runnables import RunnableConfig
from src.prompts import SYSTEM_PROMPT_QUERY_ANALYZER
from src.agent_models import TravelAgentState, TravelIntent
from src.llm_factory import get_best_llm


def analyze_query(state: TravelAgentState, config: RunnableConfig = None):
    """Analyzes travel query to extract type, trip type, and purpose."""
    user_query = state.get("regenerated_question") or state.get("user_query", "")

    if not user_query:
        return {"query_type": "trip_planning", "trip_type": "within_country_trip",
                "trip_purpose": "relaxation", "current_state": "entity_identifier"}

    formatted_prompt = SYSTEM_PROMPT_QUERY_ANALYZER.format(user_query=user_query)
    system_prompt = formatted_prompt + "\n\nRespond ONLY with valid JSON."

    try:
        llm, provider = get_best_llm(temperature=0.1)
        response = llm.invoke([{"role": "system", "content": system_prompt}])
        response_text = response.content if hasattr(response, "content") else str(response)

        json_match = re.search(r'\{[\s\S]*\}', response_text)
        result_json = json.loads(json_match.group()) if json_match else json.loads(response_text)
        intent = TravelIntent(**result_json)
    except Exception as e:
        print(f"[Query Analyzer] Error: {e}")
        intent = TravelIntent(
            reasoning="Default classification",
            query_type="trip_planning",
            trip_type="within_country_trip",
            trip_purpose="relaxation"
        )

    query_type = intent.query_type.value if intent.query_type else "trip_planning"
    trip_type = intent.trip_type.value if intent.trip_type else None
    trip_purpose = intent.trip_purpose.value if intent.trip_purpose else None

    print(f"[Query Analyzer] type={query_type}, trip={trip_type}, purpose={trip_purpose}")

    return {
        "query_type": query_type,
        "trip_type": trip_type,
        "trip_purpose": trip_purpose,
        "current_state": "entity_identifier",
        "reply_to_user": ""
    }
