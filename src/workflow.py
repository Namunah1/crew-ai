"""
LangGraph Workflow — Complete travel planning workflow
Uses a router node so every turn resumes at the correct agent.
"""
from langgraph.constants import START, END
from langgraph.graph import StateGraph
from langgraph.checkpoint.memory import MemorySaver

from src.validators import validate_intent
from src.query_analyzer import analyze_query
from src.entity_identifier import collect_missing_entities
from src.agents import get_transport_details, get_accommodation_details, create_itinerary
from src.decision import decide_next_step
from src.agent_models import TravelAgentState


def router(state: TravelAgentState) -> str:
    """
    Runs first every turn. Routes to the right agent based on current_state.
    This is what makes multi-turn work — we never blindly restart from intent_validator.
    
    State machine:
      ""                        → intent_validator  (new conversation)
      "entity_identifier"       → entity_identifier (still collecting details)
      "transport"               → decide_next_step  (transport done, ask about accom)
      "transport_waiting"       → transport_agent   (user selecting transport option)
      "decision_after_transport"→ decide_next_step  (user answering yes/no)
      "accommodation"           → decide_next_step  (accom done, ask about itinerary)
      "accommodation_waiting"   → accommodation_agent
      "decision_after_accommodation" → decide_next_step
      "itinerary"               → END               (done)
      "itinerary_waiting"       → itinerary_agent
      "done"                    → intent_validator  (restart for new trip)
    """
    current = state.get("current_state", "") or ""

    if current in ("", "done"):
        return "intent_validator"
    if current == "entity_identifier":
        return "entity_identifier"
    if current == "transport_waiting":
        return "transport_agent"
    if current in ("transport", "decision_after_transport",
                   "accommodation", "decision_after_accommodation"):
        return "decide_next_step"
    if current == "accommodation_waiting":
        return "accommodation_agent"
    if current == "itinerary_waiting":
        return "itinerary_agent"
    if current == "itinerary":
        return END

    # Unknown state — restart
    return "intent_validator"


def route_after_validator(state: TravelAgentState) -> str:
    regen = state.get("regenerated_question", "")
    reply = state.get("reply_to_user", "")
    # Non-travel: validator set reply_to_user, no regen question
    if reply and not regen:
        return END
    if regen:
        return "query_analyzer"
    return END


def route_after_entity_identifier(state: TravelAgentState) -> str:
    reply = state.get("reply_to_user", "")
    current = state.get("current_state", "")
    if reply:
        return END        # Still asking for entity — wait for user
    if current == "transport":
        return "transport_agent"
    return END


def route_after_transport(state: TravelAgentState) -> str:
    reply = state.get("reply_to_user", "")
    if reply:
        return END        # Showing transport options — wait for selection
    return "decide_next_step"


def route_after_accommodation(state: TravelAgentState) -> str:
    reply = state.get("reply_to_user", "")
    if reply:
        return END
    return "decide_next_step"


def route_after_itinerary(state: TravelAgentState) -> str:
    # Itinerary is the final step
    return END


def route_after_decision(state: TravelAgentState) -> str:
    current = state.get("current_state", "")
    reply = state.get("reply_to_user", "")

    if reply:
        return END        # Asked confirmation question — wait for user

    # User confirmed and state was updated by decision node
    if current == "accommodation":
        return "accommodation_agent"
    if current == "itinerary":
        return "itinerary_agent"

    return END


def get_travel_agent_graph(checkpointer=None):
    """Build and compile the LangGraph travel agent graph."""
    if checkpointer is None:
        checkpointer = MemorySaver()

    builder = StateGraph(TravelAgentState)

    builder.add_node("router", router)
    builder.add_node("intent_validator", validate_intent)
    builder.add_node("query_analyzer", analyze_query)
    builder.add_node("entity_identifier", collect_missing_entities)
    builder.add_node("transport_agent", get_transport_details)
    builder.add_node("accommodation_agent", get_accommodation_details)
    builder.add_node("itinerary_agent", create_itinerary)
    builder.add_node("decide_next_step", decide_next_step)

    # Entry: always route through the router first
    builder.add_edge(START, "router")

    # Router dispatches to the right node
    builder.add_conditional_edges("router", lambda s: s, {
        "intent_validator":   "intent_validator",
        "entity_identifier":  "entity_identifier",
        "transport_agent":    "transport_agent",
        "accommodation_agent":"accommodation_agent",
        "itinerary_agent":    "itinerary_agent",
        "decide_next_step":   "decide_next_step",
        END:                  END,
    })

    builder.add_conditional_edges("intent_validator", route_after_validator)
    # query_analyzer always goes to entity_identifier
    builder.add_edge("query_analyzer", "entity_identifier")
    builder.add_conditional_edges("entity_identifier", route_after_entity_identifier)
    builder.add_conditional_edges("transport_agent", route_after_transport)
    builder.add_conditional_edges("accommodation_agent", route_after_accommodation)
    builder.add_conditional_edges("itinerary_agent", route_after_itinerary)
    builder.add_conditional_edges("decide_next_step", route_after_decision)

    graph = builder.compile(checkpointer=checkpointer)
    return graph
