import sys
from pathlib import Path

import streamlit as st

# Add the project root so this UI can import the graph.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.graph.multi_agent_demo import generate_plan


st.set_page_config(page_title="Travel Planner", page_icon="✈️", layout="wide")

st.title("✈️ Travel Planning Multi-Agent System")
st.write("Enter your trip details to get a draft itinerary and budget estimate.")

with st.form("trip_request"):
    destination = st.text_input("Destination", placeholder="e.g., Tokyo")
    number_of_days = st.number_input(
        "Number of days", min_value=1, max_value=30, value=3
    )
    budget_usd = st.number_input(
        "Budget in USD", min_value=1, value=800, step=50
    )
    interests = st.multiselect(
        "Interests",
        ["history", "food", "nature", "art", "shopping", "culture"],
        default=["history", "food"],
    )

    submitted = st.form_submit_button("Create my trip plan")

if submitted:
    if not destination.strip():
        st.error("Please enter a destination.")
    elif not interests:
        st.error("Please choose at least one interest.")
    else:
        try:
            with st.spinner("The travel agents are preparing your plan..."):
                plan = generate_plan(
                    destination=destination.strip(),
                    number_of_days=int(number_of_days),
                    budget_usd=int(budget_usd),
                    interests=interests,
                )
            st.session_state["travel_plan"] = plan
        except Exception as error:
            message = str(error)
            if "429" in message or "RESOURCE_EXHAUSTED" in message:
                st.error(
                    "Groq's free-tier rate limit was reached. Wait for the limit "
                    "to reset, then submit again."
                )
            else:
                st.error(f"Planning failed: {message}")

if "travel_plan" in st.session_state:
    st.markdown("---")
    st.markdown(st.session_state["travel_plan"])
