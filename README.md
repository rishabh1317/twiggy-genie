# Twiggy Genie 

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?style=flat&logo=react&logoColor=black)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat&logo=vite&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&logo=postgresql&logoColor=white)
![Gemini](https://img.shields.io/badge/Google%20Gemini-8E75B2?style=flat&logo=googlegemini&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP-333333?style=flat)
![Evaluation](https://img.shields.io/badge/Evaluation-22%2F25%20Passed-2EA44F?style=flat)

Order food from any compatible AI assistant, over MCP.

Twiggy Genie is an AI-powered food ordering platform that allows users to discover restaurants, explore menus, manage carts, and place confirmed orders through natural-language conversations. Powered by Google Gemini and the Model Context Protocol (MCP), it makes food-ordering functionality accessible through a web application and MCP-compatible AI assistants.

## Live Application

- **Frontend:** [https://twiggy-genie-blond-six.vercel.app](https://twiggy-genie-blond-six.vercel.app)
- **Backend:** [https://twiggy-genie-rhbe.onrender.com](https://twiggy-genie-rhbe.onrender.com)
- **MCP Endpoint:** [https://twiggy-genie-rhbe.onrender.com/mcp](https://twiggy-genie-rhbe.onrender.com/mcp)
- **GitHub Repository:** [https://github.com/rishabh1317/twiggy-genie](https://github.com/rishabh1317/twiggy-genie)

The backend is hosted on Render's free tier, so the first request after inactivity may take longer to respond.

## Evaluator Access

The live application supports self-service registration and profile creation. Evaluators do not need predefined demo credentials to register.

1. Open the Twiggy Genie Live Application.
2. Register an account and create a food profile by selecting your city, delivery address, dietary preference, allergens, and budget.
3. Once your profile is created, start chatting with the AI food assistant.
4. Ask for restaurants, cuisines, or dishes matching your preferences.
5. Explore available menus and add dishes to your cart.
6. Preview your order and review the items and total.
7. Confirm the order before placing it.
8. View order history, track order status, or cancel eligible orders.

**Note:** Orders require user confirmation. Dietary preferences and allergen safeguards are applied during food discovery and ordering.

## Key Features

- **AI Food Assistant:** Understands natural-language food requests using Google Gemini.
- **Restaurant Discovery:** Search restaurants using city, cuisine, dietary preferences, and other filters.
- **Personalized Preferences:** Supports vegetarian, Jain, eggetarian, and non-vegetarian preferences, along with registered allergen information.
- **Menu Discovery:** Retrieve restaurant menus and explore available dishes.
- **Cart Management:** Add dishes, view cart contents, update quantities, remove items, and clear the cart.
- **Order Preview:** Review items, quantities, totals, delivery address, and estimated delivery time before placing an order.
- **Order Confirmation:** Requires explicit user confirmation before order placement, with additional confirmation for orders above ₹2,000.
- **Order Tracking:** Receive simulated real-time order status updates through Server-Sent Events.
- **Order Cancellation:** Cancel eligible orders according to their current status.
- **Order History:** View previous orders and their details.
- **MCP Integration:** Exposes food discovery and ordering operations through eight MCP tools.
- **Multi-turn Conversations:** Maintains conversation context across follow-up requests.
- **Tool Execution Traces:** Displays MCP tools being executed during conversations.
- **Responsive Navigation:** Supports functional Genie, Cart, and Orders views on desktop and mobile.
- **User Isolation:** Authenticated users can access only their own data and orders.
- **Safety Guardrails:** Includes dietary compatibility checks, allergen validation, and prompt-injection handling.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI |
| AI Model | Google Gemini |
| AI Agent | Python, Google GenAI SDK |
| Tool Integration | Model Context Protocol (MCP) |
| MCP Transport | Streamable HTTP |
| Database | Neon PostgreSQL, SQLAlchemy |
| Database Driver | Psycopg |
| HTTP Communication | HTTPX |
| Authentication | JWT, Argon2id |
| Validation | Pydantic |
| Real-time Communication | Server-Sent Events |
| Testing | Python test modules and evaluation scripts |
| Deployment | Vercel, Render |

## Architecture

Twiggy Genie consists of four primary components:

1. **React Frontend:** Collects user preferences and provides the chat interface, messages, cart, checkout, and order history.
2. **AI Agent:** Interprets natural-language requests and coordinates MCP tool calls.
3. **MCP Server:** Exposes restaurant discovery, menu, cart, and order operations as authenticated MCP tools.
4. **FastAPI Backend:** Handles authentication, business rules, database operations, safety validation, and order processing.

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

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed architecture, database design, order flow, and engineering decisions.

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
│   ├── mcp_server/
│   │   ├── auth.py
│   │   ├── server.py
│   │   ├── adapters.py
│   │   └── schemas.py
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
├── tests/
├── data/
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── ARCHITECTURE.md
```

## Setup and Installation

### Prerequisites

- Python 3.11 or compatible version
- Node.js and npm
- PostgreSQL database
- Google Gemini API key
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/rishabh1317/twiggy-genie.git
cd twiggy-genie
```

### 2. Create a Python Virtual Environment

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a template.

```env
DATABASE_URL=postgresql+psycopg://username:password@host/database
JWT_SECRET_KEY=your_secure_secret_key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_REQUESTS_PER_MINUTE=12
MCP_SERVER_URL=http://127.0.0.1:8000/mcp
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

For the frontend, create `frontend/.env` using `frontend/.env.example`:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Never commit your actual `.env` files, database credentials, or API keys.

### 5. Configure the Dataset

Obtain the restaurant and dish dataset through the competition-provided materials and place the required JSON files in the `data/` directory.

```text
data/
├── restaurants.json
├── dishes.json
└── intents.json
```

The dataset contains 120 restaurants, 3,000 dishes, and 40 evaluation intents across six cities: Delhi, Mumbai, Bengaluru, Hyderabad, Pune, and Chennai.

### 6. Initialize the Database

After configuring the dataset and PostgreSQL connection:

```bash
python -m scripts.seed
```

### 7. Start the Backend

```bash
python -m uvicorn backend.main:app --reload
```

Backend address:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 8. Access the MCP Server

The MCP server is integrated into the FastAPI application and starts alongside the backend. A separate server process is not required.

MCP endpoint:

```text
http://127.0.0.1:8000/mcp
```

### 9. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local Vite address, normally:

```text
http://localhost:5173
```

## MCP Tools

Twiggy Genie exposes eight MCP tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Search restaurants using filters |
| `get_menu` | Retrieve a restaurant menu |
| `add_to_cart` | Add, update, remove, or clear cart items |
| `view_cart` | Retrieve the current cart |
| `preview_order` | Preview an order before placement |
| `place_order` | Place an eligible confirmed order |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

The `add_to_cart` tool supports `add`, `set`, `remove`, and `clear` operations through a single tool interface.

### Evaluation Token

Create an authenticated evaluation user:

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

Expected response:

```json
{
  "token": "<access_token>"
}
```

Use the returned token in the authorization header when connecting to the MCP server:

```text
Authorization: Bearer <access_token>
```

To connect using MCP Inspector:

```bash
npx @modelcontextprotocol/inspector
```

Select Streamable HTTP transport, enter the MCP endpoint, and configure the bearer token.

## API Overview

The FastAPI backend provides REST API operations including:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/signup` | Register a user |
| POST | `/api/auth/login` | Authenticate a user |
| GET | `/api/users/me` | Retrieve user profile |
| PATCH | `/api/users/me` | Update user preferences |
| POST | `/api/eval/token` | Create an authenticated user token |
| GET | `/api/restaurants` | Search restaurants |
| GET | `/api/restaurants/{restaurant_id}` | Retrieve restaurant details |
| GET | `/api/restaurants/{restaurant_id}/menu` | Retrieve a restaurant menu |
| POST | `/api/search/food` | Search personalized food options |
| POST | `/api/cart/items` | Add a cart item |
| GET | `/api/cart` | View the cart |
| PATCH | `/api/cart/items/{dish_id}` | Update cart item quantity |
| DELETE | `/api/cart/items/{dish_id}` | Remove a cart item |
| DELETE | `/api/cart` | Clear the cart |
| POST | `/api/orders/preview` | Preview an order |
| POST | `/api/orders/approve` | Approve an order |
| POST | `/api/orders/approve-extra` | Approve a high-value order |
| POST | `/api/orders/place` | Place a confirmed order |
| GET | `/api/orders` | Retrieve order history |
| GET | `/api/orders/{order_id}` | Retrieve order details |
| GET | `/api/orders/{order_id}/track` | Track an order |
| GET | `/api/orders/{order_id}/stream` | Stream order status updates |
| POST | `/api/orders/{order_id}/cancel` | Cancel an eligible order |

Conversational endpoint:

```text
POST /api/chat/stream
```

## Database Design

The application uses SQLAlchemy ORM with Neon PostgreSQL for both local development and deployed database operations.

Main entities:

- **User:** Stores authentication details, dietary preference, allergens, city, delivery address, and budget.
- **Restaurant:** Stores restaurant details, cuisine, location, rating, and availability.
- **Dish:** Stores menu items, dietary information, allergens, prices, and preparation time.
- **CartItem:** Stores user-specific shopping cart items and quantities.
- **Order:** Stores order details, confirmation information, status, amount, and timestamps.
- **OrderItem:** Stores purchased dish details and price snapshots.
- **Conversation:** Stores conversation context for multi-turn interactions.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the entity relationships and database design.

## Testing and Verification

The project includes local testing and evaluation covering:

- MCP authentication and tool execution.
- User data isolation.
- Dietary and allergen safety.
- Restaurant availability restrictions.
- Cart quantity updates.
- Order preview and confirmation.
- High-value order confirmation.
- Order cancellation and tracking.
- Prompt-injection handling.
- Multi-turn conversational interactions.
- Frontend navigation and conversation state retention.

### Verified Test Results

- **Local backend:** FastAPI and PostgreSQL integration tested.
- **Local MCP verification:** MCP connection and agent tool execution tested.
- **Frontend verification:** Lint and production build passed.
- **Navigation verification:** Desktop and mobile navigation, cart display, order history, and chat history retention passed mocked browser checks.
- **Frontend deployment:** Public application deployed successfully.
- **Backend deployment:** FastAPI backend and integrated MCP server deployed successfully.
- **Authentication:** Login verified against the deployed application.

Complete external MCP verification and live order status progression testing remain pending.

Build the frontend:

```bash
npm --prefix frontend run build
```

Run frontend lint checks:

```bash
npm --prefix frontend run lint
```

### Intent Evaluation Results

The official competition intent evaluation dataset contains 40 intents. A total of 25 intents were executed and reviewed.

| Metric | Result |
|---|---:|
| Total intents evaluated | 25 |
| Completed executions | 25 |
| Execution errors | 0 |
| Automatically verified passes | 12 |
| Manually verified passes | 10 |
| Total verified passes | 22 |
| Confirmed failures | 1 |
| Unverified cases | 2 |
| Verified success rate | 88% |
| Detected constraint violations | 0 |
| Average MCP tool calls | 3.92 |
| Average response latency | 13.91 seconds |
| Recorded input tokens | 397,714 |
| Recorded output tokens | 5,072 |

The evaluation results combine automated validation and manual evidence-based review. Unverified scenarios are not counted as successful.

Zero detected constraint violations does not establish complete safety coverage.

Evaluation cost was not calculated because model pricing parameters were not configured.

Detailed results are available in [evaluations/REPORT.md](evaluations/REPORT.md).

Run the evaluation from the project root with the backend running:

```bash
python -m scripts.evaluate
```

Review recorded evaluation results:

```bash
python -m scripts.review_results
```

## Chat Metrics

The chat API returns request-level metrics:

- MCP tool-call count.
- Gemini input and output token usage.
- Chat request latency in milliseconds.
- Individual MCP tool execution duration.

These metrics are collected during the current chat request and used for performance analysis and evaluation.

The agent also includes rate-limit-aware retries, bounded execution steps, request timeouts, and read-only tool result caching.

## AI Usage

Google Gemini is used to interpret natural-language requests and support conversational food discovery and ordering.

The AI agent coordinates available MCP tools instead of directly implementing database operations.

Backend services remain responsible for authentication, dietary checks, allergen validation, cart operations, order validation, and order state changes.

ChatGPT was used for architecture planning, technical guidance, implementation assistance, debugging, and deployment. GitHub Copilot was used for frontend implementation, code refactoring, evaluation debugging, and rate-limit handling.

AI-generated suggestions were integrated iteratively and checked through local execution, debugging, API testing, and build verification.

## Security and Guardrails

- JWT-based authenticated user operations.
- Argon2id password hashing.
- User data and order isolation.
- Explicit confirmation before order placement.
- Additional confirmation for orders above ₹2,000.
- Expiring order confirmation identifiers.
- Cart consistency validation before checkout.
- Backend dietary and allergen validation.
- Prevention of orders from closed restaurants.
- Protection against unsafe recommendations involving registered allergens.
- Restaurant descriptions treated as untrusted external data.
- Backend validation of order cancellation eligibility.
- API keys and database credentials excluded from version control.

## Current Limitations

- AI conversations require a valid Gemini API key and available API quota.
- Restaurant and menu information is based on a seeded dataset.
- Order tracking is simulated and does not provide physical GPS locations.
- Payment processing and real-world restaurant fulfillment are not integrated.
- Free-tier hosting may introduce cold-start delays.
- Evaluation cost reporting remains incomplete.
- Two evaluated scenarios require additional verification.
- The application is a competition prototype and has not been independently audited for production-scale security or reliability.

## Project Status

The main application workflow has been implemented and deployed.

The public frontend and backend are hosted separately on Vercel and Render, with the MCP server integrated into the FastAPI backend and Neon PostgreSQL providing persistent storage.

All eight required MCP tools have been implemented. Local MCP integration, frontend builds, authentication, and conversational workflows have been tested.

The 25-intent evaluation has been completed with an 88% verified success rate and zero detected constraint violations. Complete live external MCP verification and evaluation cost reporting remain pending.

## License

No open-source license has been assigned. All rights are reserved by the project owner.

## Author

**Rishabh Sharma**