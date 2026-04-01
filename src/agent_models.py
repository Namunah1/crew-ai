"""
Data models for the advanced travel planning workflow
"""
from typing import List, Optional, Any, Annotated
from enum import Enum
from pydantic import BaseModel, Field
from langchain_core.messages import AnyMessage
from langgraph.graph import add_messages


class QueryType(str, Enum):
    """Query type classification"""
    TRIP_PLANNING = "trip_planning"
    INFORMATIONAL = "informational"
    SPECIFIC_SERVICE = "specific_service"


class TripType(str, Enum):
    """Trip duration classification"""
    WEEKEND_TRIP = "weekend_trip"
    WITHIN_COUNTRY_TRIP = "within_country_trip"
    ACROSS_COUNTRY_TRIP = "across_country_trip"


class TripPurpose(str, Enum):
    """Trip purpose classification"""
    HOLY_TRIP = "holy_trip"
    FAMILY_TRIP = "family_trip"
    ADVENTURE = "adventure"
    RELAXATION = "relaxation"
    BUSINESS_TRIP = "business_trip"
    CULTURAL = "cultural"
    HONEYMOON = "honeymoon"
    SOLO_TRAVEL = "solo_travel"
    GROUP_TRAVEL = "group_travel"
    FOOD_TOURISM = "food_tourism"
    WILDLIFE = "wildlife"
    SHOPPING = "shopping"
    EDUCATIONAL = "educational"
    BAG_PACK = "bag_pack"
    OTHER = "other"


class TravelIntent(BaseModel):
    """Query type and trip classification"""
    reasoning: str
    query_type: Optional[QueryType] = Field(default=None)
    trip_type: Optional[TripType] = Field(default=None)
    trip_purpose: Optional[TripPurpose] = Field(default=None)


class UserIntent(BaseModel):
    """User intent validation"""
    inquiry_type: str
    reply_to_user: str
    is_followup: bool
    regenerated_question: str
    reasoning: str


class TravelInquiry(BaseModel):
    """Entity extraction result"""
    reply_to_user: str
    regenerated_question: str
    reasoning: str
    number_of_travelers: Optional[int] = None
    budget: Optional[str] = None
    preference: Optional[str] = None


class NextStep(BaseModel):
    """Decision result"""
    user_confirmation: bool = False
    reasoning: str = ""
    reply_to_user: str = ""


class TransportDetails(BaseModel):
    """Transport recommendations"""
    reasoning: str = ""
    recommended_transport_details: Optional[str] = None
    reply_to_user: str = ""
    best_booking_sites: Optional[str] = None


class AccommodationDetails(BaseModel):
    """Accommodation recommendations"""
    reasoning: str = ""
    recommended_accommodation_details: Optional[str] = None
    reply_to_user: str = ""
    best_booking_sites: Optional[str] = None


class ItineraryDetails(BaseModel):
    """Itinerary details"""
    reasoning: str
    recommended_itinerary_details: Optional[str] = None
    reply_to_user: str = ""
    highlights: Optional[List[str]] = None


class EmailContent(BaseModel):
    """Email content"""
    subject: str = ""
    html_content: str = ""
    reply_to_user: str = ""
    email_sent: bool = False


def last_value_reducer(left: Any, right: Any) -> Any:
    """Reducer that returns the last (most recent) value"""
    return right


from typing import TypedDict

class TravelAgentState(TypedDict, total=False):
    """Complete workflow state - must be TypedDict for LangGraph"""
    user_query: str
    is_followup: bool
    regenerated_question: str
    current_state: str
    query_type: Optional[str]
    trip_type: Optional[str]
    trip_purpose: Optional[str]
    number_of_travelers: Optional[int]
    budget: Optional[str]
    preference: Optional[str]
    responses: Optional[dict]  # transport_details, accommodation_details, itinerary_details
    user_feedback: str
    reply_to_user: str
    email_id: Optional[str]
    messages: Annotated[list[AnyMessage], add_messages]
