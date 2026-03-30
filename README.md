# 🌍 City Information Agent

> An AI-powered travel assistant built with **Google Agent Development Kit (ADK)** and the **Model Context Protocol (MCP)**.  
> Ask about cities, tourist attractions, and famous landmarks — the agent fetches real-time data from Wikipedia and delivers rich, structured answers.

---

## 📋 Table of Contents

- [Project Overview](#-project-overview)
- [Architecture](#-architecture)
- [Project Structure](#-project-structure)
- [Prerequisites](#-prerequisites)
- [Setup Instructions](#-setup-instructions)
- [Running Locally](#-running-locally)
- [API Reference](#-api-reference)
- [Example Queries](#-example-queries)
- [Docker](#-docker)
- [Cloud Run Deployment](#-cloud-run-deployment)
- [IAM Authentication](#-iam-authentication)

---

## 🎯 Project Overview

This project demonstrates a production-ready pattern for building AI agents that consume external tools via **MCP** (Model Context Protocol):

| Component | Role |
|-----------|------|
| **ADK Agent** (`agent.py`) | LLM-based agent powered by Gemini that reasons about user queries |
| **MCP Client** (`mcp_client.py`) | Connects the agent to the MCP server via stdio transport |
| **MCP Server** (`mcp_server.py`) | Exposes three Wikipedia-backed tools for city information |
| **Tools** (`tools.py`) | Async functions that call the Wikipedia API for data |
| **API Server** (`server.py`) | FastAPI REST endpoint for HTTP access to the agent |

### What it does

1. **User** sends a natural-language query (e.g. *"Find tourist attractions in Paris"*)
2. **FastAPI server** forwards the query to the ADK agent
3. **Agent** (Gemini) reasons about the query and decides which MCP tool to call
4. **MCP Client** invokes the tool on the **MCP Server** via stdio
5. **MCP Server** calls the **Wikipedia API** and returns structured data
6. **Agent** synthesises the data into a polished, human-readable response
7. **Server** returns the response as JSON to the user

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT (Browser / cURL)                  │
│                                                                 │
│   POST /query  { "query": "Find attractions in Paris" }        │
└──────────────────────────┬──────────────────────────────────────┘
                           │  HTTP
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                      FastAPI Server (server.py)                  │
│                                                                  │
│   ┌────────────────────────────────────────────────────────┐     │
│   │              Google ADK Runner                         │     │
│   │   ┌────────────────────────────────────────────────┐   │     │
│   │   │           LlmAgent (agent.py)                  │   │     │
│   │   │           model: gemini-2.0-flash              │   │     │
│   │   │                                                │   │     │
│   │   │   ┌────────────────────────────────────────┐   │   │     │
│   │   │   │     McpToolset (mcp_client.py)         │   │   │     │
│   │   │   │     transport: stdio                   │   │   │     │
│   │   │   └─────────────┬──────────────────────────┘   │   │     │
│   │   └─────────────────┼──────────────────────────────┘   │     │
│   └─────────────────────┼──────────────────────────────────┘     │
└─────────────────────────┼────────────────────────────────────────┘
                          │  stdio (stdin/stdout)
                          ▼
┌──────────────────────────────────────────────────────────────────┐
│                   MCP Server (mcp_server.py)                     │
│                   FastMCP · CityInfoServer                       │
│                                                                  │
│   ┌──────────────────┐ ┌──────────────────┐ ┌─────────────────┐ │
│   │ find_tourist_    │ │ get_landmark_    │ │ get_city_       │ │
│   │ attractions()    │ │ details()        │ │ overview()      │ │
│   └───────┬──────────┘ └───────┬──────────┘ └───────┬─────────┘ │
│           │                    │                    │            │
│           └────────────────────┼────────────────────┘            │
│                                │                                 │
│                    ┌───────────▼───────────┐                     │
│                    │     tools.py          │                     │
│                    │  (Wikipedia API)      │                     │
│                    └───────────┬───────────┘                     │
└────────────────────────────────┼─────────────────────────────────┘
                                 │  HTTPS
                                 ▼
                    ┌────────────────────────┐
                    │  Wikipedia REST API    │
                    │  en.wikipedia.org      │
                    └────────────────────────┘
```

---

## 📁 Project Structure

```
track_2/
├── agent.py            # ADK LlmAgent definition + system instruction
├── mcp_client.py       # McpToolset configured for stdio connection
├── mcp_server.py       # FastMCP server exposing 3 city-info tools
├── tools.py            # Wikipedia API integration (async)
├── server.py           # FastAPI REST API wrapping the agent
├── __init__.py         # Package init for `adk web` discovery
├── requirements.txt    # Python dependencies
├── Dockerfile          # Multi-stage Docker build for Cloud Run
├── .dockerignore       # Files excluded from Docker context
├── .env.example        # Template for environment variables
├── .gitignore          # Git ignore rules
└── README.md           # This file
```

---

## ✅ Prerequisites

- **Python 3.10+** (3.11 recommended)
- **Google API Key** with access to the Gemini API
- **Docker** (for containerisation)
- **Google Cloud SDK** (`gcloud`) for Cloud Run deployment
- (Optional) **Node.js / npx** — only if using npm-based MCP servers

---

## 🛠 Setup Instructions

### 1. Clone and navigate

```bash
cd track_2
```

### 2. Create a virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
# Copy the template
cp .env.example .env

# Edit .env and set your Google API key
# GOOGLE_API_KEY=your-actual-key-here
```

> **Important:** You need a valid `GOOGLE_API_KEY` from [Google AI Studio](https://aistudio.google.com/apikey) with Gemini API access.

---

## 🚀 Running Locally

### Option A: FastAPI server (recommended)

```bash
python server.py
```

The server starts at **http://localhost:8000**.  
Open **http://localhost:8000/docs** for the interactive Swagger UI.

### Option B: ADK Web UI

```bash
# From the parent directory of track_2
adk web
```

Navigate to `http://localhost:8000` and select the `track_2` agent.

### Option C: Quick test with cURL

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Find tourist attractions in Paris"}'
```

---

## 📡 API Reference

### `POST /query`

Send a query to the City Information Agent.

**Request body:**

```json
{
  "query": "Tell me about the Eiffel Tower",
  "session_id": "optional-uuid-for-conversation-continuity"
}
```

**Response:**

```json
{
  "session_id": "abc-123",
  "query": "Tell me about the Eiffel Tower",
  "response": "## The Eiffel Tower\n\nThe Eiffel Tower is a wrought-iron lattice tower on the Champ de Mars in Paris...",
  "status": "success"
}
```

### `GET /health`

Health check endpoint.

```json
{ "status": "healthy", "service": "city_info_agent" }
```

### `GET /`

Welcome page with API overview and example queries.

---

## 💬 Example Queries

| Query | Tool Called |
|-------|-----------|
| *"Find tourist attractions in Paris"* | `find_tourist_attractions` |
| *"Tell me about the Eiffel Tower"* | `get_landmark_details` |
| *"What are famous places in Tokyo?"* | `find_tourist_attractions` |
| *"Give me an overview of Rome"* | `get_city_overview` |
| *"What is the history of London?"* | `get_city_overview` |
| *"Describe the Taj Mahal"* | `get_landmark_details` |
| *"Recommend places to visit in Sydney"* | `find_tourist_attractions` |

---

## 🐳 Docker

### Build the image

```bash
docker build -t city-info-agent .
```

### Run the container

```bash
docker run -p 8080:8080 \
  -e GOOGLE_API_KEY=your-key-here \
  city-info-agent
```

Test:

```bash
curl http://localhost:8080/health
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Famous places in Tokyo"}'
```

---

## ☁️ Cloud Run Deployment

### Step 1: Set your GCP project

```bash
export PROJECT_ID=your-gcp-project-id
export REGION=us-central1
export SERVICE_NAME=city-info-agent

gcloud config set project $PROJECT_ID
```

### Step 2: Enable required APIs

```bash
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com
```

### Step 3: Create Artifact Registry repository (first time only)

```bash
gcloud artifacts repositories create docker-repo \
  --repository-format=docker \
  --location=$REGION \
  --description="Docker images"
```

### Step 4: Build & push with Cloud Build

```bash
gcloud builds submit --tag $REGION-docker.pkg.dev/$PROJECT_ID/docker-repo/$SERVICE_NAME
```

### Step 5: Deploy to Cloud Run

```bash
gcloud run deploy $SERVICE_NAME \
  --image $REGION-docker.pkg.dev/$PROJECT_ID/docker-repo/$SERVICE_NAME \
  --region $REGION \
  --platform managed \
  --port 8080 \
  --memory 512Mi \
  --cpu 1 \
  --min-instances 0 \
  --max-instances 5 \
  --set-env-vars "GOOGLE_API_KEY=your-key-here" \
  --allow-unauthenticated
```

> **For production**, use Secret Manager instead of inline env vars:
> ```bash
> # Create secret
> echo -n "your-key" | gcloud secrets create google-api-key --data-file=-
>
> # Deploy with secret reference
> gcloud run deploy $SERVICE_NAME \
>   --set-secrets "GOOGLE_API_KEY=google-api-key:latest" \
>   ...
> ```

### Step 6: Verify

```bash
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME --region $REGION --format 'value(status.url)')

curl $SERVICE_URL/health

curl -X POST $SERVICE_URL/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Tourist attractions in Barcelona"}'
```

---

## 🔒 IAM Authentication

For production deployments, restrict access with IAM:

### Remove public access

```bash
gcloud run deploy $SERVICE_NAME \
  --region $REGION \
  --no-allow-unauthenticated
```

### Grant invocation access to specific users/services

```bash
# Grant to a user
gcloud run services add-iam-policy-binding $SERVICE_NAME \
  --region $REGION \
  --member="user:developer@example.com" \
  --role="roles/run.invoker"

# Grant to a service account
gcloud run services add-iam-policy-binding $SERVICE_NAME \
  --region $REGION \
  --member="serviceAccount:my-sa@my-project.iam.gserviceaccount.com" \
  --role="roles/run.invoker"
```

### Call with authentication

```bash
# Get identity token and call the service
TOKEN=$(gcloud auth print-identity-token)

curl -X POST $SERVICE_URL/query \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "Tell me about the Colosseum"}'
```

### Token-based access for downstream services

```python
import google.auth.transport.requests
import google.oauth2.id_token

def get_authenticated_response(url, query):
    auth_req = google.auth.transport.requests.Request()
    token = google.oauth2.id_token.fetch_id_token(auth_req, url)
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    response = requests.post(f"{url}/query", json={"query": query}, headers=headers)
    return response.json()
```

---

## 📝 License

This project is provided as-is for educational and demonstration purposes.

---

<p align="center">
  Built with ❤️ using <strong>Google ADK</strong> + <strong>MCP</strong> + <strong>FastAPI</strong>
</p>
