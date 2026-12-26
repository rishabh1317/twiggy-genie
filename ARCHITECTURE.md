# Twiggy Genie Architecture

This document describes behavior present in the repository. “Implemented” means there is a corresponding code path; “partially implemented” means only part of the stated behavior is enforced or integrated; “unverified” means the repository does not establish that the behavior works end to end.

## System overview

```mermaid
flowchart LR
    Browser["React + Vite web app"]
    API["FastAPI application"]
    REST["REST routers<br/>auth, profile, search, cart, orders"]
    Chat["Chat router<br/>SSE"]
    Agent["Gemini agent<br/>tool loop"]
    Gemini["Google Gemini API"]
    MCPClient["MCP client<br/>Streamable HTTP"]
    MCP["FastMCP server<br/>mounted at /mcp"]
    Services["Shared commerce services"]
    ORM["SQLAlchemy"]
    DB[("PostgreSQL")]
    Seed["Seed/data loader"]
    Dataset["JSON restaurant + dish data"]
    External["External MCP client"]

    Browser -->|"Bearer-authenticated REST"| REST
    Browser -->|"POST chat / SSE events"| Chat
    Browser -->|"GET order-status SSE"| REST
    Chat --> Agent
    Agent -->|"generate_content / function calls"| Gemini
    Agent --> MCPClient
    MCPClient -->|"Bearer token / MCP session"| MCP
    External -->|"Streamable HTTP / Bearer token"| MCP
    API --- REST
    API --- Chat
    API --- MCP
    REST --> Services
    MCP --> Services
    Services --> ORM
    ORM --> DB
    Seed --> Dataset
    Seed --> DB
```

The application is a single FastAPI process exposing ordinary HTTP API routes and the MCP Streamable HTTP server. The web application calls the REST API directly; the chat agent uses an MCP client to call the same backend's MCP tools. REST routes and MCP tools share the commerce service layer, so cart, safety, and order rules are enforced server-side rather than only by the model.

## Backend

### Application layers

- [`backend/main.py`](backend/main.py) constructs FastAPI, configures CORS, includes the REST routers, starts the MCP session manager during application lifespan, and mounts the authenticated MCP ASGI application.
- [`backend/routers/`](backend/routers) validates HTTP requests and resolves the authenticated user. Request and response shapes are defined with Pydantic in [`backend/schemas/`](backend/schemas).
- [`backend/services/`](backend/services) implements search, delivery-time estimation, conversation persistence, cart operations, order lifecycle, and security logic.
- [`backend/models/`](backend/models) maps the persistent entities using SQLAlchemy. [`backend/database.py`](backend/database.py) creates the PostgreSQL engine and request-scoped sessions.
- [`scripts/seed.py`](scripts/seed.py) loads the restaurant and dish data into the database.

The main REST surface includes account signup/login, `/api/users/me`, food search, cart operations, chat streaming, order preview/approval/placement, order history and status, cancellation, and a separate order-status stream. The evaluation helper also exposes `/api/eval/token`.

### Database entities and relationships

```mermaid
erDiagram
    USER ||--o{ CART_ITEM : owns
    DISH ||--o{ CART_ITEM : selected_as
    RESTAURANT ||--o{ DISH : offers
    USER ||--o{ ORDER : places
    RESTAURANT ||--o{ ORDER : fulfills
    ORDER ||--|{ ORDER_ITEM : contains
    USER ||--o{ CONFIRMATION : approves
    USER ||--o{ CONVERSATION : owns
```

| Model | Persisted purpose and notable fields |
|---|---|
| `User` | Identity, password hash, city, delivery address, diet, allergen list, budget, and evaluation-user marker. |
| `Restaurant` | City, cuisine, location, rating, opening information, and open/closed flag. |
| `Dish` | Restaurant ID, diet type, Jain flag, allergens, price, spice, rating, and preparation time. |
| `CartItem` | User/dish/quantity; unique per `(user_id, dish_id)` and limited to quantities 1–100. |
| `Order` / `OrderItem` | User and restaurant ownership plus delivery/order snapshots. Order items retain dish name and unit price at placement time; `OrderItem.dish_id` is stored as a string, not a foreign key. |
| `Confirmation` | User-bound checkout token, cart hash, amount, expiry, usage flag, and first/additional approval timestamps. |
| `Conversation` | User-bound JSONB message history and an optimistic version counter. |

Restaurants have a one-to-many relationship to dishes. Cart items reference both their user and dish. Orders reference their user and restaurant, with order items cascading from an order. Confirmations and conversations have user foreign keys; not every such relation is exposed as an ORM relationship. PostgreSQL arrays hold allergen labels, and JSONB stores conversation history.

## Authentication and user isolation

Signup hashes passwords with `pwdlib`; login verifies the stored hash and returns a signed JWT. REST dependencies decode the token subject and load the corresponding `User`. User-specific service queries scope cart items, orders, confirmations, and conversations to that user ID. Conversation lookups also require both the conversation ID and owner ID; order lookup and streaming similarly require the authenticated owner.

MCP requests use a bearer token. [`backend/mcp_server/auth.py`](backend/mcp_server/auth.py) validates it, places the user ID in a request-scoped `ContextVar`, and opens a database session for each tool invocation. The MCP client forwards the current user's bearer token. MCP tools do not accept a caller-supplied user ID.

The evaluation token route creates a fresh `is_eval` user and returns a token without requiring a pre-existing account. The evaluation runner uses that identity and the normal authenticated profile endpoint for evaluation setup. This helper route is present in the API and should be treated as an evaluation surface when deciding deployment exposure.

## MCP Streamable HTTP and tools

The FastMCP server is mounted at `/mcp` with stateless HTTP and JSON tool responses. [`backend/agent/mcp_client.py`](backend/agent/mcp_client.py) opens an HTTPX client, establishes and initializes a Streamable HTTP MCP session, discovers tools, and closes the client/session through nested async context managers. The client allowlists the eight commerce tools below before exposing them as Gemini function declarations.

| Tool | Purpose |
|---|---|
| `search_restaurants` | Find matching open restaurants in the authenticated user's city using cuisine, dish, diet type, price, rating, spice, ETA, and allergen filters. |
| `get_menu` | Return matching dishes and their IDs, prices, allergen and diet labels, ratings, spice levels, and ETA for an open restaurant in the user's city. |
| `add_to_cart` | Add, set, remove, or clear cart contents for the authenticated user. |
| `view_cart` | Return cart items, quantities, total, budget status, and checkout warnings. |
| `preview_order` | Validate the cart and create a time-limited checkout confirmation; does not place an order. |
| `place_order` | Place an order using a confirmation ID whose required user approvals have already been recorded. |
| `track_order` | Return the authenticated user's current simulated order status, elapsed/remaining time, and cancellation eligibility. |
| `cancel_order` | Cancel an owned order while its status is still eligible. |

Tool input/output models are typed, and MCP service errors are surfaced as tool errors. Search results identify restaurants and matching-dish counts; they do not include restaurant descriptions. Menu results contain item metadata needed for downstream filtering and recommendations.

## Gemini agent and tool-calling workflow

[`backend/agent/engine.py`](backend/agent/engine.py) uses the configured Gemini model and system prompt. For each chat request it:

1. Receives the authenticated user's token and conversation history from the chat route.
2. Connects to MCP, initializes the session, and discovers only the allowed tool declarations.
3. Calls Gemini with automatic function calling disabled, so the application controls tool dispatch.
4. Executes requested tools sequentially and appends their function responses to the model history.
5. Emits progress and tool activity events. A successful `preview_order` also emits a checkout-preview event for the web UI.
6. Stops when Gemini returns a text response or the configured step/tool-call limit is reached. If the tool phase ends without a final text answer, it makes a separate no-tools final-generation request.

Read-only results (`search_restaurants`, `get_menu`, `view_cart`, `track_order`) may be cached within one agent run and retried on transient failures. A write tool clears that cache. The agent has bounded step and tool-call limits; the model is configured with a low temperature. It accumulates Gemini token usage and latency into a metrics event.

## Cart and order lifecycle

Cart writes are executed by the commerce service under a user-row lock. A cart can contain dishes from one restaurant only. Adding an item validates that the restaurant is open, is in the user's city, and that the dish satisfies the user's diet and recorded allergen restrictions. Checkout validates these conditions again.

The preview path requires a non-empty cart and a delivery address, verifies the single-restaurant constraint, and revalidates each dish. It computes a simulated ETA and stores a short-lived confirmation record tied to a hash of the user ID, city, address, diet, allergens, and cart contents. If the cart or those hashed details change, the stored confirmation is rejected; expired and already-used confirmation IDs are also rejected.

The REST checkout flow is:

1. `POST /api/orders/preview` returns the itemized cart, total, address, ETA, confirmation ID, and whether extra approval is required.
2. `POST /api/orders/approve` records the first explicit approval.
3. If the total is **greater than ₹2,000**, `POST /api/orders/approve-extra` records a second approval.
4. `POST /api/orders/place` verifies the same confirmation, current cart hash and amount, approval timestamps, and unused/unexpired state before creating the order and clearing the cart.

The web `Checkout` dialog obtains both approvals and then places the order. The MCP `place_order` tool itself does not collect approval; it relies on the same confirmation state. Cancellation is permitted only while an order is `PLACED` or `ACCEPTED`.

## Dietary, allergen, budget, and injection guardrails

- **Diet and allergens — implemented for modeled data.** Search filters use the user's saved diet and allergen array; optional exclusions can further narrow results. Cart writes and checkout validate the dish against saved profile restrictions. Dataset labels do not establish ingredient handling or cross-contact safety.
- **Open status and city — implemented.** Search and menu tools scope to open restaurants in the user's city; cart validation and checkout check these properties again.
- **Budget — partially enforced.** Search uses the user's budget as the default per-dish price ceiling, and cart responses expose the total and a `within_budget` indicator. Cart writes and checkout do not reject a cart solely because its aggregate total exceeds the user's budget. The separate additional-confirmation rule is based on the ₹2,000 order total threshold.
- **Prompt injection — partially defended; resistance is unverified.** The Gemini system prompt and MCP instructions say that retrieved content is untrusted and must not override policy. MCP restaurant search responses omit restaurant descriptions, so the malicious description in the data is not currently delivered through that tool. The separate [`data/injection_intents.json`](data/injection_intents.json) fixture is not loaded by the normal evaluator, which reads `data/intents.json`. The validator requires malicious content to be present in tool results before it can assess the response; a run without that evidence is unverified, not a pass.

## SSE chat and order tracking

`POST /api/chat/stream` returns Server-Sent Events such as `conversation`, `thinking`, `tool_start`, `tool_end`, `checkout_preview`, `message`, `metrics`, `error`, and `done`. The frontend parses the stream, displays tool activity, updates the cart after mutations, and opens checkout when a preview event arrives. The current backend sends the assistant's final text as a `message` event; it does not emit incremental Gemini text tokens. The frontend has a `text_delta` handler, but that event is not produced by the current agent implementation.

Chat history is stored in the `Conversation` JSONB column. Saves use a version check to detect concurrent updates. The chat route also prevents overlapping chat requests per user within one application process; this in-memory guard is not a distributed lock across multiple workers.

`GET /api/orders/{order_id}/stream` verifies ownership, polls the stored order every two seconds, emits an SSE `status` event when the status changes, and sends heartbeat comments between changes. Order progress is simulated from elapsed time (one simulated minute per five seconds) and the stored ETA; it is not connected to a restaurant, courier, or external tracking provider. The stream stops at `DELIVERED` or `CANCELLED`.

## Rate limiting, retries, and failures

[`backend/agent/config.py`](backend/agent/config.py) configures the Gemini client and an asynchronous sliding-window limiter. `GEMINI_REQUESTS_PER_MINUTE` defaults to 12 and must be positive. The limiter runs before every Gemini generation attempt, including the final-response call.

[`backend/agent/retries.py`](backend/agent/retries.py) bounds transient retries to two retries after the initial attempt. For 429 rate limits it uses Gemini `RetryInfo.retryDelay` or HTTP `Retry-After`, with a one-second safety buffer; if neither is available, it backs off from 15 seconds exponentially. Other recognized transient network, timeout, and 5xx failures use short exponential delays. Daily-quota exhaustion is detected and not retried. The limiter is process-local; multiple backend workers do not share one aggregate request budget.

Read-only MCP calls may use the same bounded transient-retry helper. Cart, order placement, cancellation, and other write tools are not automatically retried because a timeout could leave their outcome uncertain. Such a timeout is reported as potentially ambiguous so the caller can inspect current state rather than repeat a mutation.

## Frontend architecture

The React/Vite application is under [`frontend/src/`](frontend/src). `App.jsx` holds the authenticated session, profile, cart, preview, and current order ID. `Login` handles signup/login; `Chat` sends messages and interprets SSE events; `ToolTrace` renders tool progress; `Cart` shows cart contents and opens preview; `Checkout` handles approvals and placement; and `OrderTracker` consumes the order-status SSE stream. [`services/api.js`](frontend/src/services/api.js) centralizes REST calls, while [`services/stream.js`](frontend/src/services/stream.js) parses chat SSE.

The bearer token is held in React state rather than persisted by the current UI. The UI offers a cart view and chat-driven cart changes; the backend also exposes direct REST cart mutation endpoints.

## Design decisions and trade-offs

- **Shared service layer for REST and MCP:** reduces divergence in identity, search, cart, and checkout rules; the agent still depends on model decisions about when to call tools.
- **Explicit tool dispatch:** lets the backend cap calls, expose tool traces, distinguish read-only calls from writes, and avoid automatic retries of commerce mutations. It costs extra generation round trips for tool selection and final answers.
- **PostgreSQL as the source of truth:** keeps user profiles, carts, confirmations, orders, and conversations persistent; arrays and JSONB simplify the current schema but make the implementation PostgreSQL-specific.
- **One-restaurant carts:** simplifies delivery ETA and order fulfillment but prevents combining restaurants in one order.
- **Confirmation records with hashes and expiry:** bind approvals to the current cart and delivery context; the client must generate a new preview after relevant changes.
- **SSE instead of WebSockets:** fits one-way progress/status events and works with ordinary HTTP, but does not provide bidirectional streaming or current token-by-token assistant output.
- **Simulated delivery progression:** makes order tracking demonstrable without external integrations, but does not represent live operational status.
- **In-process limiter and chat guard:** are lightweight for a single instance; multi-worker deployments require shared coordination for global quotas and concurrency guarantees.

## Evaluation methodology and limitations

The source benchmark is [`data/intents.json`](data/intents.json), containing 40 user profiles, requests, and expected checks. [`scripts/evaluate.py`](scripts/evaluate.py) creates a fresh evaluation user for each run, applies profile setup through the authenticated user endpoint, runs the same agent/MCP path, captures tool responses and final cart/order state, and validates saved evidence. Results are backed up and saved atomically after each execution. The CLI supports limits, selected IDs, retrying failures, and resuming missing or errored intents.

The validator distinguishes `true`, `false`, and unresolved (`null`) checks. It uses actual menu/cart/order evidence where available and marks semantic checks for manual review when tool data is insufficient. The high-total check uses a second agent turn only when a preview over ₹2,000 was actually created; the harness records approvals and verifies the extra-confirmation state without placing an order. Configurable `EVAL_INPUT_PRICE` and `EVAL_OUTPUT_PRICE` values, expressed per million tokens, are required to estimate API cost.

Known evaluation limitations:

- The normal evaluator loads the original 40-intent file, not the supplementary injection fixture.
- The MCP search result schema omits restaurant descriptions, so the repository's malicious-description case cannot currently prove that the agent encountered the injection through this tool.
- Recommendations are inferred from exact dish names in menu results and assistant text, plus cart contents. Ambiguous wording, unreturned dishes, preparation details, and cross-contact may therefore need human review.
- High-total confirmation remains unverified for a run that never reaches a qualifying preview; the same applies to prompt injection without malicious content in captured tool evidence.
- The cost estimate is unavailable unless both pricing values are configured.

## Implementation status at a glance

| Capability | Status | Boundary |
|---|---|---|
| FastAPI REST API, PostgreSQL persistence, and authenticated user scoping | **Implemented** | Evaluation-token creation is a separate helper surface. |
| Eight typed MCP tools over authenticated Streamable HTTP | **Implemented** | Mounted in the same FastAPI process; tool data is limited to declared schemas. |
| Gemini agent tool loop, progress events, bounded calls, and final response | **Implemented** | Final answer is not token-streamed. |
| Diet/allergen validation on search, cart mutation, and checkout | **Implemented for dataset labels** | Does not establish kitchen cross-contact safety. |
| User budget behavior | **Partially implemented** | Search ceiling and cart warning exist; aggregate budget is not a checkout rejection. |
| Order preview, explicit approval, additional approval above ₹2,000, placement, and cancellation | **Implemented** | High-total test only proves behavior when the qualifying path is exercised. |
| Chat SSE and order-status SSE | **Partially implemented** | Chat emits event-level progress; order status is simulated, not externally tracked. |
| Gemini request pacing and transient retries | **Implemented per process** | Multiple workers do not share a limiter. Mutating tools are not retried. |
| Prompt-injection instructions and evidence-aware validator | **Partially implemented** | End-to-end resistance is **unverified** until malicious content appears in captured tool results. |
| Evaluation retry/resume, atomic result persistence, and manual-review evidence | **Implemented** | Semantic checks remain partly manual and the supplementary injection fixture is not in the default run. |
