from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field


# Load GROQ_API_KEY from the .env file in the project root.
project_root = Path(__file__).resolve().parents[2]
load_dotenv(project_root / ".env")


# Each day of the itinerary has a title and a list of activities.
class DayPlan(BaseModel):
    title: str
    activities: list[str]


# The model returns one numeric estimate for each category.
class BudgetBreakdown(BaseModel):
    accommodation_usd: float = Field(ge=0)
    food_usd: float = Field(ge=0)
    local_transport_usd: float = Field(ge=0)
    attractions_usd: float = Field(ge=0)
    buffer_usd: float = Field(ge=0)


# This defines the structure we want the model to return.
class Itinerary(BaseModel):
    overview: str
    days: list[DayPlan]
    budget: BudgetBreakdown


# This is the shared data passed between graph nodes.
class TravelState(TypedDict):
    destination: str
    number_of_days: int
    budget_usd: int
    interests: list[str]
    itinerary: dict
    calculated_total_usd: float
    budget_message: str


# Configure Groq to return data matching the Itinerary structure.
model = ChatGroq(model="openai/gpt-oss-20b", temperature=0)
structured_model = model.with_structured_output(Itinerary)


# Node 1: Ask the model to create the itinerary and cost estimates.
def create_itinerary(state: TravelState) -> dict:
    prompt = f"""
    Create a draft {state['number_of_days']}-day itinerary for
    {state['destination']}.

    Budget: ${state['budget_usd']} USD for one person, excluding airfare.
    Interests: {", ".join(state['interests'])}.

    Include one entry for each day and estimates for all budget categories.
    Prices and opening hours are not live-verified, so mention that in
    the overview.
    """

    response = structured_model.invoke(prompt)
    itinerary = Itinerary.model_validate(response)

    return {"itinerary": itinerary.model_dump()}


# Node 2: Add the category estimates using Python.
def check_budget(state: TravelState) -> dict:
    categories = state["itinerary"]["budget"]
    total = sum(categories.values())

    return {"calculated_total_usd": total}


# This function chooses which budget-reporting node runs next.
def route_by_budget(state: TravelState) -> str:
    if state["calculated_total_usd"] <= state["budget_usd"]:
        return "within_budget"

    return "over_budget"


# Node 3a: Report that the estimate is within budget.
def report_within_budget(state: TravelState) -> dict:
    message = (
        f"Within budget: ${state['calculated_total_usd']:.2f} "
        f"of ${state['budget_usd']}."
    )
    return {"budget_message": message}


# Node 3b: Report how much the estimate exceeds the budget.
def report_over_budget(state: TravelState) -> dict:
    overage = state["calculated_total_usd"] - state["budget_usd"]
    message = f"Over budget by ${overage:.2f}; review the plan."

    return {"budget_message": message}


# Assemble the nodes and connections into a graph.
builder = StateGraph(TravelState)

builder.add_node("create_itinerary", create_itinerary)
builder.add_node("check_budget", check_budget)
builder.add_node("report_within_budget", report_within_budget)
builder.add_node("report_over_budget", report_over_budget)

builder.add_edge(START, "create_itinerary")
builder.add_edge("create_itinerary", "check_budget")

builder.add_conditional_edges(
    "check_budget",
    route_by_budget,
    {
        "within_budget": "report_within_budget",
        "over_budget": "report_over_budget",
    },
)

builder.add_edge("report_within_budget", END)
builder.add_edge("report_over_budget", END)

travel_graph = builder.compile()


# Example trip request to send through the graph.
destination = input("Destination: ").strip()
number_of_days = int(input("Number of days: "))
budget_usd = int(input("Budget in USD: "))
interests = [
    item.strip()
    for item in input("Interests, separated by commas: ").split(",")
    if item.strip()
]

if not destination:
    raise ValueError("Destination cannot be empty.")

if number_of_days <= 0:
    raise ValueError("Number of days must be greater than zero.")

if budget_usd <= 0:
    raise ValueError("Budget must be greater than zero.")

result = travel_graph.invoke(
    {
        "destination": destination,
        "number_of_days": number_of_days,
        "budget_usd": budget_usd,
        "interests": interests,
        "itinerary": {},
        "calculated_total_usd": 0.0,
        "budget_message": "",
    }
)


# Validate the returned itinerary and display it.
itinerary = Itinerary.model_validate(result["itinerary"])

print(itinerary.overview)

for day_number, day in enumerate(itinerary.days, start=1):
    print(f"\nDay {day_number}: {day.title}")

    for activity in day.activities:
        print(f"- {activity}")


# Display the estimates returned by the model.
print("\nEstimated budget breakdown:")

for category, amount in itinerary.budget.model_dump().items():
    label = category.replace("_usd", "").replace("_", " ").title()
    print(f"- {label}: ${amount:.2f}")


# This total and message come from the graph's Python budget nodes.
print(f"\nCalculated estimate: ${result['calculated_total_usd']:.2f}")
print(result["budget_message"])
