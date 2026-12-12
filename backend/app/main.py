from fastapi import FastAPI

from app.api.v1.auth import router as auth_router
from app.api.v1.events import router as events_router

app = FastAPI(
    title="Event Ticket Booking System API",
    version="1.0.0",
    description="Authentication API for the Incubyte assessment.",
)
app.include_router(auth_router)
app.include_router(events_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}
