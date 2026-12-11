from fastapi import FastAPI
from app.api.routes.routes import router as routes_router
from app.api.routes.disruptions import router as disruptions_router

app = FastAPI(
    title="Wasalni AI",
    description="Intelligent Transportation Route Planner",
    version="1.0.0",
)

from fastapi.middleware.cors import CORSMiddleware
from app.api.routes.areas import router as areas_router
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])
app.include_router(areas_router, prefix="/api")
app.include_router(routes_router, prefix="/api")
app.include_router(disruptions_router, prefix="/api")


@app.get("/")
def home():
    return {
        "message": "Welcome to Wasalni AI",
        "status": "Backend is running successfully",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
