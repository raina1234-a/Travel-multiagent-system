from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field


# Load the key from the project's root .env file.
project_root = Path(__file__).resolve().parents[2]
load_dotenv(project_root / ".env")

model = ChatGroq(model="openai/gpt-oss-20b", temperature=0)


class DayPlan(BaseModel):
    title: str
    activities: list[str]


class BudgetBreakdown(BaseModel):
    accommodation_usd: float = Field(ge=0)
    food_usd: float = Field(ge=0)
    local_transport_usd: float = Field(ge=0)
    attractions_usd: float = Field(ge=0)
    buffer_usd: float = Field(ge=0)


class Itinerary(BaseModel):
    overview: str
    days: list[DayPlan]
    budget: BudgetBreakdown


structured_model = model.with_structured_output(
    Itinerary,
)


class TravelState(TypedDict):
    destination: str
    number_of_days: int
    budget_usd: int
    interests: list[str]
    destination_notes: str
    accommodation_notes: str
    transport_notes: str
    itinerary: dict
    calculated_total_usd: float
    budget_message: str
    final_response: str


def supervisor(state: TravelState) -> dict:
    """Check the request before sending it through the worker agents."""
    if not state["destination"].strip():
        raise ValueError("Destination cannot be empty.")
    if state["number_of_days"] <= 0:
        raise ValueError("Number of days must be greater than zero.")
    if state["budget_usd"] <= 0:
        raise ValueError("Budget must be greater than zero.")

    return {}


def destination_agent(state: TravelState) -> dict:
    prompt = f"""
    Give a short general-knowledge introduction to {state['destination']}
    for a traveler interested in {", ".join(state['interests'])}.

    Mention a few relevant areas or attractions. Do not claim you checked
    current opening hours, current prices, or live availability. Keep it
    concise and say that details need verification.
    """
    answer = model.invoke(prompt)
    return {"destination_notes": answer.text}


def accommodation_agent(state: TravelState) -> dict:
    prompt = f"""
    Suggest suitable types of accommodation for a {state['number_of_days']}-day
    trip to {state['destination']} with a total budget of
    ${state['budget_usd']} USD.

    Give general neighborhood and lodging-type suggestions. Do not claim
    current hotel availability or live prices. Keep it concise.
    """
    answer = model.invoke(prompt)
    return {"accommodation_notes": answer.text}


def transport_agent(state: TravelState) -> dict:
    prompt = f"""
    Suggest practical ways to get around {state['destination']} during a
    {state['number_of_days']}-day trip.

    Give general transport guidance only. Do not claim you checked live
    schedules, routes, or fares. Keep it concise.
    """
    answer = model.invoke(prompt)
    return {"transport_notes": answer.text}


def itinerary_agent(state: TravelState) -> dict:
    prompt = f"""
    Create a draft {state['number_of_days']}-day itinerary for
    {state['destination']}.

    Traveler interests: {", ".join(state['interests'])}
    Total budget: ${state['budget_usd']} USD for one person, excluding airfare.

    Destination context:
    {state['destination_notes']}

    General accommodation suggestions:
    {state['accommodation_notes']}

    General transport suggestions:
    {state['transport_notes']}

    Return one itinerary entry for each day. Estimate these whole-trip
    budget categories in USD: accommodation, food, local transport,
    attractions, and buffer. Do not present estimates as live prices.
    """

    response = structured_model.invoke(prompt)
    itinerary = Itinerary.model_validate(response)

    return {"itinerary": itinerary.model_dump()}


def budget_checker(state: TravelState) -> dict:
    categories = state["itinerary"]["budget"]
    total = sum(categories.values())

    if total <= state["budget_usd"]:
        message = f"Within budget: ${total:.2f} of ${state['budget_usd']}."
    else:
        message = (
            f"Over budget by ${total - state['budget_usd']:.2f}; "
            "review the estimates."
        )

    return {
        "calculated_total_usd": total,
        "budget_message": message,
    }


def aggregator(state: TravelState) -> dict:
    itinerary = Itinerary.model_validate(state["itinerary"])

    lines = [
        f"TRAVEL PLAN: {state['destination']}",
        "",
        itinerary.overview,
        "",
        "DESTINATION NOTES",
        state["destination_notes"],
        "",
        "ACCOMMODATION IDEAS",
        state["accommodation_notes"],
        "",
        "TRANSPORT IDEAS",
        state["transport_notes"],
        "",
        "DAY-BY-DAY ITINERARY",
    ]

    for day_number, day in enumerate(itinerary.days, start=1):
        lines.append(f"\nDay {day_number}: {day.title}")
        for activity in day.activities:
            lines.append(f"- {activity}")

    lines.extend(["", "ESTIMATED BUDGET"])
    for category, amount in itinerary.budget.model_dump().items():
        label = category.replace("_usd", "").replace("_", " ").title()
        lines.append(f"- {label}: ${amount:.2f}")

    lines.extend(
        [
            "",
            f"Calculated total: ${state['calculated_total_usd']:.2f}",
            state["budget_message"],
            "",
            "Prices, opening hours, and availability are not live-verified.",
        ]
    )

    return {"final_response": "\n".join(lines)}


def build_graph():
    builder = StateGraph(TravelState)

    builder.add_node("supervisor", supervisor)
    builder.add_node("destination_agent", destination_agent)
    builder.add_node("accommodation_agent", accommodation_agent)
    builder.add_node("transport_agent", transport_agent)
    builder.add_node("itinerary_agent", itinerary_agent)
    builder.add_node("budget_checker", budget_checker)
    builder.add_node("aggregator", aggregator)

    builder.add_edge(START, "supervisor")
    builder.add_edge("supervisor", "destination_agent")
    builder.add_edge("destination_agent", "accommodation_agent")
    builder.add_edge("accommodation_agent", "transport_agent")
    builder.add_edge("transport_agent", "itinerary_agent")
    builder.add_edge("itinerary_agent", "budget_checker")
    builder.add_edge("budget_checker", "aggregator")
    builder.add_edge("aggregator", END)

    return builder.compile()


travel_graph = build_graph()


def generate_plan(
    destination: str,
    number_of_days: int,
    budget_usd: int,
    interests: list[str],
) -> str:
    result = travel_graph.invoke(
        {
            "destination": destination,
            "number_of_days": number_of_days,
            "budget_usd": budget_usd,
            "interests": interests,
            "destination_notes": "",
            "accommodation_notes": "",
            "transport_notes": "",
            "itinerary": {},
            "calculated_total_usd": 0.0,
            "budget_message": "",
            "final_response": "",
        }
    )

    return result["final_response"]


if __name__ == "__main__":
    destination = input("Destination: ").strip()
    number_of_days = int(input("Number of days: "))
    budget_usd = int(input("Budget in USD: "))
    interests = [
        item.strip()
        for item in input("Interests, separated by commas: ").split(",")
        if item.strip()
    ]

    print(
        generate_plan(
            destination=destination,
            number_of_days=number_of_days,
            budget_usd=budget_usd,
            interests=interests,
        )
    )
