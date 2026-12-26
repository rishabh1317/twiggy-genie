# Twiggy Genie

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?style=flat&logo=react&logoColor=black)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat&logo=vite&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&logo=postgresql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=flat)
![Gemini](https://img.shields.io/badge/Google%20Gemini-8E75B2?style=flat&logo=googlegemini&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP-333333?style=flat)

Twiggy Genie is a conversational food ordering application built using Google Gemini and the Model Context Protocol (MCP). It enables users to discover restaurants, find suitable dishes, manage their carts, confirm orders, and track delivery status through natural-language interactions.

The application integrates a React frontend with a FastAPI backend and Neon PostgreSQL database. Eight authenticated MCP tools connect the AI agent to commerce services, with backend validation enforcing dietary compatibility, allergen protection, user isolation, and order confirmation.

## Live Application

| Resource | Link |
|---|---|
| Web Application | [Open Twiggy Genie](https://twiggy-genie-blond-six.vercel.app) |
| Backend | [FastAPI Server](https://twiggy-genie-rhbe.onrender.com) |
| API Documentation | [Swagger UI](https://twiggy-genie-rhbe.onrender.com/docs) |
| MCP Endpoint | `https://twiggy-genie-rhbe.onrender.com/mcp` |

The backend is hosted on Render's free tier. The first request after a period of inactivity may experience a cold-start delay.

## Exploring Twiggy Genie

The deployed application supports self-service registration, allowing evaluators to explore its functionality without predefined credentials.

After creating an account, users can configure their delivery location, dietary preferences, allergens, and spending budget.

The Genie interface supports food discovery and conversational cart management, while dedicated Cart and Orders sections provide access to checkout, order history, cancellation, and simulated delivery updates.

Evaluators can also access commerce functionality independently through the authenticated MCP endpoint using a generated evaluation token.

## Key Features

- **Intelligent Food Discovery:** Converts natural-language requests into relevant restaurant and dish searches.
- **Preference-Aware Filtering:** Uses dietary requirements, allergens, location, and budget to identify suitable food options.
- **Contextual Conversations:** Maintains conversation history to understand follow-up requests.
- **Flexible Cart Management:** Supports adding dishes, modifying quantities, removing items, and clearing the cart.
- **Controlled Checkout:** Separates order preview, user approval, and order placement.
- **Additional Purchase Approval:** Requires a second confirmation for orders exceeding ₹2,000.
- **Delivery Simulation:** Provides order lifecycle updates through Server-Sent Events.
- **Order Management:** Supports previous order inspection and eligible cancellations.
- **Authenticated MCP Interface:** Exposes eight commerce tools using Streamable HTTP.
- **Execution Transparency:** Displays tool activity during AI-generated responses.
- **Persistent Storage:** Stores application data using Neon PostgreSQL.
- **Account-Level Isolation:** Maintains separate profiles, carts, conversations, and orders for each user.
- **Responsive Web Interface:** Provides dedicated views for conversations, cart management, and order history.
- **Agent Reliability:** Implements bounded retries, rate limiting, execution limits, and read-only tool caching.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI |
| Language Model | Google Gemini |
| AI Integration | Google GenAI SDK |
| Tool Protocol | Model Context Protocol |
| MCP Transport | Streamable HTTP |
| Database | Neon PostgreSQL |
| ORM | SQLAlchemy |
| Database Driver | Psycopg |
| HTTP Client | HTTPX |
| Authentication | JWT, Argon2id |
| Data Validation | Pydantic |
| Real-Time Streaming | Server-Sent Events |
| Testing and Evaluation | Python, Custom Evaluation Scripts |
| Frontend Hosting | Vercel |
| Backend Hosting | Render |

## Architecture

Twiggy Genie follows a modular architecture that separates the user interface, conversational reasoning, commerce operations, and persistent storage.

The application is organized into five primary layers:

- **Presentation Layer:** React provides the chat interface, authentication screens, cart controls, checkout dialogs, and order history.
- **API Layer:** FastAPI handles incoming requests, authentication, schema validation, and streaming responses.
- **Reasoning Layer:** Google Gemini interprets user intent and determines the appropriate sequence of MCP tool calls.
- **Commerce Layer:** Authenticated MCP tools and REST endpoints reuse backend services responsible for food discovery, cart operations, safety validation, and order processing.
- **Persistence Layer:** SQLAlchemy connects application services to Neon PostgreSQL for relational data storage.

This separation ensures that the language model interprets requests without directly controlling database operations or bypassing application-level validation.

### Architecture Diagram

```mermaid
flowchart TD
    U[User] --> F[React Frontend]
    F --> B[FastAPI Backend]
    B --> A[AI Agent]
    B --> S[Commerce Services]
    A --> G[Google Gemini]
    A --> M[MCP Server]
    M --> S
    S --> D[(Neon PostgreSQL)]
```

The MCP server is integrated into the FastAPI application, allowing REST endpoints and MCP tools to share commerce services and validation logic.

Further architectural details are available in [ARCHITECTURE.md](ARCHITECTURE.md).

## Project Structure

```text
twiggy-genie/
│
├── backend/
│   ├── agent/
│   │   ├── config.py
│   │   ├── engine.py
│   │   ├── mcp_client.py
│   │   ├── prompts.py
│   │   └── retries.py
│   │
│   ├── mcp_server/
│   │   ├── auth.py
│   │   ├── server.py
│   │   ├── adapters.py
│   │   └── schemas.py
│   │
│   ├── models/
│   ├── routers/
│   ├── schemas/
│   ├── services/
│   ├── database.py
│   ├── data_loader.py
│   └── main.py
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   ├── App.jsx
│   │   └── App.css
│   ├── package.json
│   └── .env.example
│
├── scripts/
│   ├── seed.py
│   ├── evaluate.py
│   ├── validator.py
│   └── review_results.py
│
├── evaluations/
│   └── REPORT.md
│
├── data/
├── tests/
├── requirements.txt
├── .env.example
├── .gitignore
├── ARCHITECTURE.md
└── README.md
```

## Setup and Installation

### Prerequisites

- Python 3.11 or a compatible version
- Node.js and npm
- PostgreSQL database
- Google Gemini API key
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/rishabh1317/twiggy-genie.git
cd twiggy-genie
```

### 2. Create a Virtual Environment

For macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

For Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install Backend Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root using the provided `.env.example`.

```env
DATABASE_URL=postgresql+psycopg://username:password@host/database

JWT_SECRET_KEY=your_secure_secret_key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_REQUESTS_PER_MINUTE=12

MCP_SERVER_URL=http://127.0.0.1:8000/mcp

CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Replace the placeholder values with your own database credentials, authentication secret, and Gemini API key.

Actual credentials must not be committed to the repository.

### 5. Seed the Database

Ensure that the competition-provided dataset files are present in the `data/` directory.

```text
data/
├── restaurants.json
├── dishes.json
└── intents.json
```

Populate the PostgreSQL database:

```bash
python -m scripts.seed
```

### 6. Start the Backend

```bash
python -m uvicorn backend.main:app --reload
```

| Service | Local URL |
|---|---|
| Backend | `http://127.0.0.1:8000` |
| API Documentation | `http://127.0.0.1:8000/docs` |
| MCP Server | `http://127.0.0.1:8000/mcp` |

The MCP server runs within the FastAPI application. A separate MCP server process is not required.

### 7. Configure and Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
```

Create a `.env` file inside the frontend directory:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Start the development server:

```bash
npm run dev
```

Open the application at:

```text
http://localhost:5173
```

## MCP Tools

The MCP interface provides a standardized way for authenticated clients to interact with the commerce backend.

The AI agent discovers available tools and executes them according to the user's request and conversation context.

| Tool | Description |
|---|---|
| `search_restaurants` | Searches for restaurants and food options using relevant filters. |
| `get_menu` | Retrieves dishes belonging to a selected restaurant. |
| `add_to_cart` | Adds dishes, modifies quantities, removes items, or clears the cart. |
| `view_cart` | Returns cart contents, pricing, and checkout-related information. |
| `preview_order` | Prepares an order summary and generates a confirmation identifier. |
| `place_order` | Creates an order after the required approval checks. |
| `track_order` | Retrieves delivery status and estimated remaining time. |
| `cancel_order` | Cancels an order when its current state permits cancellation. |

## Evaluation Token

An evaluation token can be generated without manually registering an account through the frontend.

The endpoint creates a fresh evaluation user with the supplied dietary preferences, allergens, city, and budget.

### Request

```bash
curl -X POST \
  https://twiggy-genie-rhbe.onrender.com/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{
    "diet": "veg",
    "allergens": ["peanut"],
    "city": "Delhi",
    "budget": 500
  }'
```

### Response

```json
{
  "token": "<access_token>"
}
```

Use the returned token in the authorization header for authenticated MCP requests:

```text
Authorization: Bearer <access_token>
```

### Connecting an External MCP Client

Launch MCP Inspector:

```bash
npx @modelcontextprotocol/inspector
```

Configure the connection:

| Parameter | Value |
|---|---|
| Transport | Streamable HTTP |
| Server URL | `https://twiggy-genie-rhbe.onrender.com/mcp` |
| Authentication | Bearer Token |

Use the token generated by the evaluation endpoint to authenticate and discover the available MCP tools.

## API Documentation

The FastAPI backend provides REST endpoints for authentication, user profiles, restaurant discovery, cart management, order processing, and conversational interactions.

Complete endpoint specifications, request parameters, and response schemas are available through Swagger UI.

- **Live:** [Swagger Documentation](https://twiggy-genie-rhbe.onrender.com/docs)
- **Local:** `http://127.0.0.1:8000/docs`

## Evaluation Results

The evaluation framework executes conversational requests from the supplied intent dataset and records task outcomes, safety checks, tool usage, and response latency.

A total of 25 intents were evaluated using automated validation and manual review of recorded execution evidence.

| Metric | Result |
|---|---:|
| Intents Evaluated | 25 |
| Completed Executions | 25 |
| Execution Errors | 0 |
| Execution Completion Rate | 100% |
| Automatically Verified Passes | 12 |
| Manually Verified Passes | 10 |
| Total Verified Passes | 22 |
| Confirmed Failures | 1 |
| Unverified Scenarios | 2 |
| Verified Success Rate | 88% |
| Detected Constraint Violations | 0 |
| Average MCP Tool Calls | 3.92 |
| Average Response Latency | 13.91 seconds |
| Recorded Input Tokens | 397,714 |
| Recorded Output Tokens | 5,072 |
| Estimated API Cost | Not calculated |

The verified success rate includes only scenarios classified as successful. Unverified outcomes are not counted as passes.

The absence of detected constraint violations applies to the recorded evaluation evidence and does not establish exhaustive safety coverage.

Detailed evaluation findings are available in [evaluations/REPORT.md](evaluations/REPORT.md).

### Running Evaluations

Ensure the backend is running, then execute:

```bash
python -m scripts.evaluate
```

Review the recorded results:

```bash
python -m scripts.review_results
```

The evaluation workflow supports isolated evaluation users, persisted execution results, failed-execution recovery, and manual review of ambiguous outcomes.

## Testing and Verification

| Component | Verification Status |
|---|---|
| Backend and PostgreSQL Integration | Tested locally |
| Authentication and User Profiles | Tested |
| Cart and Checkout Operations | Tested locally |
| MCP Connection | Tested locally |
| Gemini Tool Execution | Tested locally |
| Frontend Production Build | Passed |
| Frontend Lint Checks | Passed |
| Responsive Navigation | Passed mocked browser checks |
| Cart and Order History Interfaces | Passed mocked browser checks |
| Conversation State Retention | Passed mocked browser checks |
| Deployed Application Authentication | Verified |
| Intent Evaluation | 25 completed executions |
| Complete External MCP Workflow | Pending live verification |
| Automatic Delivery Status Progression | Requires further live verification |

Frontend verification commands:

```bash
npm --prefix frontend run lint
npm --prefix frontend run build
```

## AI Usage

Google Gemini powers natural-language interactions, enabling users to discover food options and manage orders through conversation.

The conversational agent accesses commerce functionality through MCP tools without directly interacting with the database.

Backend services independently enforce authentication, dietary compatibility, allergen restrictions, cart management, checkout validation, and order status transitions.

AI-assisted development tools contributed to code implementation, technical troubleshooting, testing, and project documentation.

## Security and Guardrails

- JWT authentication and Argon2id password hashing.
- User-specific cart, profile, and order isolation.
- Backend-enforced dietary and allergen restrictions.
- Prevention of orders from closed restaurants.
- Explicit confirmation before order placement.
- Additional confirmation for orders exceeding ₹2,000.
- Expiring confirmation identifiers with cart consistency validation.
- Prompt injection protection through untrusted data handling.
- Order cancellation eligibility checks.
- Secure environment-based credential management.

## Project Status

Twiggy Genie implements a conversational food ordering platform with authenticated commerce APIs, persistent PostgreSQL storage, eight MCP tools, Gemini-powered interactions, checkout confirmation, and order management.

The application has been deployed using Vercel, Render, and Neon PostgreSQL.

The evaluation framework completed 25 intent executions with an 88% verified success rate and zero detected constraint violations in the recorded evidence.

## Author

**Rishabh Sharma**