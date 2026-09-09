from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    app_name: str = "AgniDrishti AI"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173"
    database_url: str = "postgresql+psycopg://agnidrishti:change_me@localhost:5432/agnidrishti"
    firms_map_key: str = ""
    firms_api_base_url: str = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
    firms_raw_response_dir: str = str(PROJECT_ROOT / "data" / "raw" / "firms")
    osm_overpass_url: str = "https://overpass-api.de/api/interpreter"
    osm_overpass_fallback_url: str = "https://overpass.private.coffee/api/interpreter"
    osm_context_radius_m: int = 5000
    worldcover_base_url: str = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"
    worldcover_cache_dir: str = str(PROJECT_ROOT / "data" / "cache" / "worldcover")
    sentinel_stac_url: str = "https://stac.dataspace.copernicus.eu/v1/"
    sentinel_aoi_radius_m: int = 3000
    feature_recurrence_radius_m: int = 500
    classification_persistent_score: int = 60
    classification_transient_score: int = 45
    classification_high_baseline_score: int = 60
    classification_min_class_score: int = 45
    classification_min_score_margin: int = 10
    event_cluster_radius_m: int = 500
    event_cluster_time_window_hours: int = 6
    ai_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    deepseek_api_key: str = ""
    deepseek_model: str = "deepseek-v4-flash"
    deepseek_base_url: str = "https://api.deepseek.com"

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
