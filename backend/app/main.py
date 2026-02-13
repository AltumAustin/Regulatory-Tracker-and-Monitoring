from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.utils.logging import setup_logging

setup_logging()

app = FastAPI(
    title="Altum Legal — Regulatory Tracker",
    description="Regulatory tracking and monitoring system for AI infrastructure and autonomous systems",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
