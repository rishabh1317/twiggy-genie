# Twiggy Genie — AI-Powered Food Ordering over MCP

Twiggy Genie is an AI-powered food ordering platform that enables users to discover restaurants, explore menus, manage carts, and place orders using natural language through Model Context Protocol (MCP).

Built for AccioJob AI Open — AI Engineer, Build Track.

## Features

- Natural-language food discovery and ordering
- Gemini-powered conversational AI agent
- Remote MCP server with eight typed tools
- JWT-based authentication and user profiles
- Dietary and allergen-aware food recommendations
- Budget, cuisine, rating, spice and delivery ETA filters
- Multi-turn conversations and cart modifications
- Order preview and explicit confirmation
- Additional confirmation for orders above ₹2,000
- Streaming chat with visible tool-call traces
- Live cart panel
- Order tracking and cancellation support

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL (Neon) |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Authentication | JWT |
| MCP | Official Python MCP SDK |
| AI Model | Google Gemini |
| Streaming | Server-Sent Events (SSE) |

## Architecture

```text
Genie Web App           External MCP Client
      |                         |
Gemini AI Agent                 |
      |                         |
      +------ MCP Server -------+
                 |
          Commerce Services
                 |
           SQLAlchemy ORM
                 |
          Neon PostgreSQL
```

The Genie agent and external MCP clients use the same MCP tools and commerce services. Business rules and safety checks are enforced at the backend rather than relying exclusively on LLM instructions.

## Dataset

The application uses the provided Twiggy Genie dataset containing:

- 120 restaurants
- 3,000 dishes
- 6 Indian cities
- 40 sample evaluation intents

Supported cities: Delhi, Mumbai, Bengaluru, Hyderabad, Pune and Chennai.

## Project Structure

```text
twiggy-genie/
├── backend/
│   ├── agent/
│   ├── mcp_server/
│   ├── models/
│   ├── schemas/
│   ├── routers/
│   ├── services/
│   ├── database.py
│   └── main.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   └── services/
│   └── package.json
├── data/
├── scripts/
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── ARCHITECTURE.md
```

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/rishabh1317/twiggy-genie.git
cd twiggy-genie
```

### 2. Create a Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install backend dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Configure the required values using your PostgreSQL database, Gemini API key and JWT secret.

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DATABASE
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
MCP_SERVER_URL=http://127.0.0.1:8000/mcp
```

Refer to `.env.example` for the complete environment variable configuration, including authentication settings.

Never commit actual API keys, database credentials or authentication secrets.

### 5. Seed the database

```bash
python -m scripts.seed
```

### 6. Start the backend

```bash
python -m uvicorn backend.main:app --reload
```

Backend: http://localhost:8000

Swagger documentation: http://localhost:8000/docs

### 7. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Configure the frontend environment file