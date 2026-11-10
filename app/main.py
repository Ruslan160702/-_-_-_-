from fastapi import FastAPI
from app.api.routes import auth, habits, internal, users

app = FastAPI(title="Habit Tracker API", version="0.1.0")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(habits.router, prefix="/api/v1")
app.include_router(internal.router, prefix="/api/v1")

@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok"}
