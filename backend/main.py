import os
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.routers import search
from backend.routers import cart
from backend.routers import orders
from backend.routers import chat
from backend.routers import tracking


from contextlib import asynccontextmanager

from backend.mcp_server.server import mcp, mcp_app
from backend.mcp_server.auth import MCPAuthMiddleware

from backend.database import get_db
from backend.models import Restaurant, Dish

from backend.routers import (
    restaurants,
    dishes,
    auth,
    users,
    eval
)
@asynccontextmanager
async def lifespan(app: FastAPI):

    async with mcp.session_manager.run():

        yield

app = FastAPI(
    title="Twiggy Commerce API",
    description="Commerce backend for Twiggy Genie",
    version="0.8.0",
    lifespan=lifespan
)
origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins],
    allow_credentials=False,
    allow_methods=["GET","POST","PATCH","DELETE","OPTIONS"],
    allow_headers=["Authorization","Content-Type"]
)

app.include_router(restaurants.router)
app.include_router(dishes.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(eval.router)
app.include_router(search.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(chat.router)
app.include_router(tracking.router)

@app.get("/", tags=["General"])
def home():
    return {
        "message": "Welcome to Twiggy Commerce API"
    }


@app.get("/api/health", tags=["General"])
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))

    return {
        "status": "healthy",
        "database": "connected"
    }


@app.get("/api/stats", tags=["General"])
def get_stats(db: Session = Depends(get_db)):
    return {
        "total_restaurants": db.query(Restaurant).count(),
        "total_dishes": db.query(Dish).count()
    }

app.mount(
    "/",
    MCPAuthMiddleware(mcp_app)
)
