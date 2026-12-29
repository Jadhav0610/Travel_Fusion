from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.configuration.settings import settings
from app.database.connection import close_mongo_connection, connect_to_mongo
from app.middleware.error_handler import register_exception_handlers
from app.middleware.logging_middleware import RequestLoggingMiddleware
from app.middleware.rate_limiter import limiter
from app.routes.assistant_routes import router as assistant_router
from app.routes.auth_routes import router as auth_router
from app.routes.budget_routes import router as budget_router
from app.routes.favorite_routes import router as favorite_router
from app.routes.hotel_routes import router as hotel_router
from app.routes.landmark_routes import router as landmark_router
from app.routes.navigation_routes import router as navigation_router
from app.routes.notification_routes import router as notification_router
from app.routes.place_routes import router as place_router
from app.routes.prediction_routes import router as prediction_router
from app.routes.review_routes import router as review_router
from app.routes.tourism_routes import router as tourism_router
from app.routes.trip_routes import router as trip_router
from app.routes.user_routes import router as user_router
from app.routes.weather_routes import router as weather_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo()
    yield
    await close_mongo_connection()


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered travel planning platform — landmark recognition, smart itineraries, "
    "hotel & attraction recommendations, navigation, weather, budgeting, and a RAG travel assistant.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(SlowAPIMiddleware)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

register_exception_handlers(app)

Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(assistant_router, prefix=settings.API_V1_PREFIX)
app.include_router(user_router, prefix=settings.API_V1_PREFIX)
app.include_router(landmark_router, prefix=settings.API_V1_PREFIX)
app.include_router(prediction_router, prefix=settings.API_V1_PREFIX)
app.include_router(tourism_router, prefix=settings.API_V1_PREFIX)
app.include_router(hotel_router, prefix=settings.API_V1_PREFIX)
app.include_router(trip_router, prefix=settings.API_V1_PREFIX)
app.include_router(budget_router, prefix=settings.API_V1_PREFIX)
app.include_router(review_router, prefix=settings.API_V1_PREFIX)
app.include_router(favorite_router, prefix=settings.API_V1_PREFIX)
app.include_router(notification_router, prefix=settings.API_V1_PREFIX)
app.include_router(weather_router, prefix=settings.API_V1_PREFIX)
app.include_router(navigation_router, prefix=settings.API_V1_PREFIX)
app.include_router(place_router, prefix=settings.API_V1_PREFIX)


@app.get("/api/health", tags=["Health"], summary="Health check")
async def health_check():
    return {"success": True, "message": f"{settings.APP_NAME} is running", "data": {"env": settings.APP_ENV}}
