from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.router import api_router
from app.api.firms import router as firms_router
from app.api.weather import router as weather_router
from app.api.osm import router as osm_router
from app.api.worldcover import router as worldcover_router
from app.api.sentinel import router as sentinel_router
from app.api.industrial import router as industrial_router
from app.api.features import router as features_router
from app.api.classification import router as classification_router
from app.api.risk import router as risk_router
from app.api.events import router as events_router
from app.api.reviews import router as reviews_router
from app.api.system import router as system_router
from app.api.chat import router as chat_router
from app.core.config import get_settings

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(api_router, prefix=settings.api_v1_prefix)
app.include_router(firms_router)
app.include_router(weather_router)
app.include_router(osm_router)
app.include_router(worldcover_router)
app.include_router(sentinel_router)
app.include_router(industrial_router)
app.include_router(features_router)
app.include_router(classification_router)
app.include_router(risk_router)
app.include_router(events_router)
app.include_router(reviews_router)
app.include_router(system_router)
app.include_router(chat_router)


@app.get("/", tags=["root"])
def root() -> dict[str, str]:
    return {"service": settings.app_name, "docs": "/docs", "health": f"{settings.api_v1_prefix}/health"}
