
from contextlib import asynccontextmanager
from pathlib import Path

import joblib
from fastapi import FastAPI
from sqlalchemy import text

from app.core.database import engine

from app.routers.upload import router as upload_router

from app.routers.analytics import router as analytics_router

from app.routers.customers import router as customers_router

from app.routers.forecast import router as forecast_router
from app.routers.products import router as products_router
from app.routers.chat import router as chat_router

from fastapi.middleware.cors import CORSMiddleware
from app.routers.datasets import router as datasets_router


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACT_DIR = PROJECT_ROOT / "ml" / "artifacts"


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.models = {}

    try:
        rfm_path = ARTIFACT_DIR / "rfm_kmeans.joblib"
        forecast_path = ARTIFACT_DIR / "demand_forecast.joblib"

        app.state.models["segmentation"] = joblib.load(rfm_path)
        app.state.models["forecasting"] = joblib.load(forecast_path)

    except Exception as error:
        print(f"Model loading failed: {error}")

    yield

    engine.dispose()


app = FastAPI(
    title="CommerceIQ API",
    description="AI-powered Retail Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(datasets_router, prefix="/api")
app.include_router(upload_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(customers_router, prefix="/api")
app.include_router(forecast_router, prefix="/api")
app.include_router(products_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://commerceiq-m66a.onrender.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)








@app.get("/api/health")
def health_check():
    db_status = "disconnected"

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            db_status = "connected"
    except Exception as error:
        print(f"Database connection failed: {error}")

    models_loaded = (
        len(app.state.models) == 2
    )

    status = (
        "ok"
        if db_status == "connected" and models_loaded
        else "degraded"
    )

    return {
        "status": status,
        "db": db_status,
        "models_loaded": models_loaded
    }
