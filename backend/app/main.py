import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import options

# These files are the FastAPI application. Entry point of the API. Create FastAPI app, sets up CORS (controls which frontends can call the API), and registers the router

app = FastAPI(
    title="FQE Options Data API",
    description="Historical and live synthetic options quotes for 20 tickers.",
    version="1.0.0",
)

_origins = ["http://localhost:5173"]
if os.environ.get("FRONTEND_URL"):
    _origins.append(os.environ["FRONTEND_URL"])

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(options.router, prefix="/api/v1")