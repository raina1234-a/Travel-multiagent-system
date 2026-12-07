# Travel Planning Multi-Agent System with LangGraph

An AI-powered travel planning application using multiple specialized agents,
LangGraph, Groq, and Streamlit. It creates draft itineraries and budget
estimates; prices, opening hours, and availability are not live-verified.

## Technology Stack

- Python
- LangGraph
- LangChain
- Groq API (`openai/gpt-oss-20b`)
- FastAPI
- Streamlit

## Agents

1. Supervisor Agent
2. Destination Research Agent
3. Itinerary Planning Agent
4. Accommodation Agent
5. Transport Booking Agent
6. Response Aggregator Agent

## Setup

1. Create a Groq API key at [Groq Console](https://console.groq.com/keys).
2. Copy `.env.example` to `.env` and set `GROQ_API_KEY` in `.env`.
3. Install dependencies in your activated virtual environment:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Run the web app from the project root:

   ```powershell
   python -m streamlit run frontend\app.py
   ```

The command-line graph can also be run with `python backend\graph\first_graph.py`.
