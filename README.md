<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:5B21B6,50:7C3AED,100:C4B5FD&height=200&section=header&text=AI%20Travel%20Planner&fontSize=38&fontColor=FFFFFF&animation=fadeIn&fontAlignY=38&desc=Multi-Agent%20Planning%20%7C%20LangGraph%20%7C%20LLMs&descAlignY=60&descSize=16" alt="Purple gradient AI travel planner banner" width="100%" />

  <img src="https://img.shields.io/badge/Agents-LangGraph-7C3AED?style=for-the-badge" alt="LangGraph agents" />
  <img src="https://img.shields.io/badge/API-FastAPI-8B5CF6?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Interface-Streamlit-6D28D9?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit" />
  <img src="https://img.shields.io/badge/LLM-Groq-5B21B6?style=for-the-badge" alt="Groq" />
</div>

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
