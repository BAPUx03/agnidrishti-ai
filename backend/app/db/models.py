from datetime import date, datetime, time
from sqlalchemy import Date, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Time, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class ThermalDetection(Base):
    """Normalized FIRMS thermal detection; geometry can be added with GeoAlchemy2 migrations."""
    __tablename__ = "thermal_detections"
    __table_args__ = (UniqueConstraint("latitude", "longitude", "acq_date", "acq_time", "sensor", name="uq_thermal_detection_identity"), Index("ix_thermal_detection_lat_lon_date", "latitude", "longitude", "acq_date"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    acq_date: Mapped[date] = mapped_column(Date, nullable=False)
    acq_time: Mapped[time] = mapped_column(Time, nullable=False)
    sensor: Mapped[str] = mapped_column(String(64), nullable=False)
    satellite: Mapped[str | None] = mapped_column(String(64))
    instrument: Mapped[str | None] = mapped_column(String(64))
    confidence: Mapped[str | None] = mapped_column(String(32))
    frp: Mapped[float | None] = mapped_column(Float)
    brightness: Mapped[float | None] = mapped_column(Float)
    daynight: Mapped[str | None] = mapped_column(String(4))
    scan: Mapped[float | None] = mapped_column(Float)
    track: Mapped[float | None] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    raw_detection: Mapped[dict] = mapped_column(JSON, nullable=False)
    weather_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    weather_id: Mapped[int | None] = mapped_column(ForeignKey("weather_observations.id"))
    weather: Mapped["WeatherObservation | None"] = relationship(back_populates="detections")
    osm_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    nearest_industrial_name: Mapped[str | None] = mapped_column(String(255))
    nearest_industrial_type: Mapped[str | None] = mapped_column(String(128))
    nearest_industrial_distance_m: Mapped[float | None] = mapped_column(Float)
    worldcover_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    land_cover_code: Mapped[int | None] = mapped_column(Integer)
    land_cover_name: Mapped[str | None] = mapped_column(String(64))
    land_cover_source: Mapped[str | None] = mapped_column(String(64))
    worldcover_tile_name: Mapped[str | None] = mapped_column(String(128))
    land_cover_sampled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_forest: Mapped[bool | None] = mapped_column(nullable=True)
    is_cropland: Mapped[bool | None] = mapped_column(nullable=True)
    is_built_up: Mapped[bool | None] = mapped_column(nullable=True)
    is_water: Mapped[bool | None] = mapped_column(nullable=True)
    is_natural_vegetation: Mapped[bool | None] = mapped_column(nullable=True)
    sentinel_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    sentinel_scene_id: Mapped[int | None] = mapped_column(ForeignKey("sentinel_scenes.id"))
    sentinel_scene: Mapped["SentinelScene | None"] = relationship(back_populates="detections")
    industrial_context_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    nearest_verified_facility_name: Mapped[str | None] = mapped_column(String(255))
    nearest_verified_facility_type: Mapped[str | None] = mapped_column(String(64))
    nearest_verified_facility_distance_m: Mapped[float | None] = mapped_column(Float)
    facility_source: Mapped[str | None] = mapped_column(String(128))
    facility_verified: Mapped[bool | None] = mapped_column(nullable=True)
    feature_record: Mapped["EventFeatures | None"] = relationship(back_populates="detection", uselist=False)
    classification_record: Mapped["Classification | None"] = relationship(back_populates="detection", uselist=False)
    risk_assessment: Mapped["RiskAssessment | None"] = relationship(back_populates="detection", uselist=False)
    event_membership: Mapped["EventDetection | None"] = relationship(back_populates="detection", uselist=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class WeatherObservation(Base):
    """Cached Open-Meteo hourly observation, reusable by nearby duplicate detections."""
    __tablename__ = "weather_observations"
    __table_args__ = (UniqueConstraint("latitude", "longitude", "observed_at", name="uq_weather_observation_cache"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    temperature_2m: Mapped[float | None] = mapped_column(Float)
    relative_humidity_2m: Mapped[float | None] = mapped_column(Float)
    precipitation: Mapped[float | None] = mapped_column(Float)
    cloud_cover: Mapped[float | None] = mapped_column(Float)
    wind_speed_10m: Mapped[float | None] = mapped_column(Float)
    wind_direction_10m: Mapped[float | None] = mapped_column(Float)
    wind_gusts_10m: Mapped[float | None] = mapped_column(Float)
    raw_response: Mapped[dict] = mapped_column(JSON, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    detections: Mapped[list[ThermalDetection]] = relationship(back_populates="weather")


class OsmContextFeature(Base):
    """Cached industrial context returned by a bounded Overpass query."""
    __tablename__ = "osm_context_features"
    __table_args__ = (UniqueConstraint("cache_latitude", "cache_longitude", "radius_m", "osm_type", "osm_element_id", name="uq_osm_context_cache_element"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cache_latitude: Mapped[float] = mapped_column(Float, nullable=False)
    cache_longitude: Mapped[float] = mapped_column(Float, nullable=False)
    radius_m: Mapped[int] = mapped_column(Integer, nullable=False)
    osm_element_id: Mapped[int] = mapped_column(Integer, nullable=False)
    osm_type: Mapped[str] = mapped_column(String(16), nullable=False)
    name: Mapped[str | None] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(128), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    tags: Mapped[dict] = mapped_column(JSON, nullable=False)
    distance_m: Mapped[float] = mapped_column(Float, nullable=False)
    source_endpoint: Mapped[str] = mapped_column(String(255), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class OsmContextQuery(Base):
    """Sentinel row so even a successful empty Overpass result is cached."""
    __tablename__ = "osm_context_queries"
    __table_args__ = (UniqueConstraint("cache_latitude", "cache_longitude", "radius_m", name="uq_osm_context_query_cache"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cache_latitude: Mapped[float] = mapped_column(Float, nullable=False)
    cache_longitude: Mapped[float] = mapped_column(Float, nullable=False)
    radius_m: Mapped[int] = mapped_column(Integer, nullable=False)
    source_endpoint: Mapped[str] = mapped_column(String(255), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class SentinelScene(Base):
    """Cached best Sentinel-2 L2A STAC result for a small hotspot AOI and date."""
    __tablename__ = "sentinel_scenes"
    __table_args__ = (UniqueConstraint("cache_latitude", "cache_longitude", "reference_date", "radius_m", name="uq_sentinel_scene_cache"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cache_latitude: Mapped[float] = mapped_column(Float, nullable=False)
    cache_longitude: Mapped[float] = mapped_column(Float, nullable=False)
    reference_date: Mapped[date] = mapped_column(Date, nullable=False)
    radius_m: Mapped[int] = mapped_column(Integer, nullable=False)
    sentinel_status: Mapped[str] = mapped_column(String(16), nullable=False)
    product_id: Mapped[str | None] = mapped_column(String(255))
    acquisition_datetime: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cloud_cover: Mapped[float | None] = mapped_column(Float)
    bbox: Mapped[list | None] = mapped_column(JSON)
    stac_item_url: Mapped[str | None] = mapped_column(String(1024))
    assets: Mapped[dict | None] = mapped_column(JSON)
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="Copernicus Data Space")
    raw_item: Mapped[dict | None] = mapped_column(JSON)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    detections: Mapped[list[ThermalDetection]] = relationship(back_populates="sentinel_scene")


class IndustrialFacility(Base):
    """Provenance-preserving India industrial registry; coordinates may be unresolved."""
    __tablename__ = "industrial_facilities"
    __table_args__ = (Index("ix_industrial_facility_coordinates", "latitude", "longitude"), Index("ix_industrial_facility_normalized_name", "normalized_name"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False)
    facility_type: Mapped[str] = mapped_column(String(64), nullable=False)
    operator: Mapped[str | None] = mapped_column(String(255))
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    state: Mapped[str | None] = mapped_column(String(128))
    district: Mapped[str | None] = mapped_column(String(128))
    source: Mapped[str] = mapped_column(String(128), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    verified: Mapped[bool] = mapped_column(nullable=False, default=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class EventFeatures(Base):
    """Explainable, deterministic feature snapshot for one thermal detection."""
    __tablename__ = "event_features"
    __table_args__ = (Index("ix_event_features_detection", "detection_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    detection_id: Mapped[int] = mapped_column(ForeignKey("thermal_detections.id"), unique=True, nullable=False)
    persistence_score: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_deviation_score: Mapped[float | None] = mapped_column(Float)
    baseline_status: Mapped[str] = mapped_column(String(32), nullable=False)
    feature_values: Mapped[dict] = mapped_column(JSON, nullable=False)
    feature_reasons: Mapped[dict] = mapped_column(JSON, nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    detection: Mapped[ThermalDetection] = relationship(back_populates="feature_record")


class Classification(Base):
    __tablename__ = "classifications"
    __table_args__ = (Index("ix_classifications_detection", "detection_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    detection_id: Mapped[int] = mapped_column(ForeignKey("thermal_detections.id"), unique=True, nullable=False)
    predicted_class: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    class_scores_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    reason_codes_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    model_type: Mapped[str] = mapped_column(String(32), nullable=False, default="rules_v1")
    model_version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0.0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    detection: Mapped[ThermalDetection] = relationship(back_populates="classification_record")


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    __table_args__ = (Index("ix_risk_assessments_detection", "detection_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    detection_id: Mapped[int] = mapped_column(ForeignKey("thermal_detections.id"), unique=True, nullable=False)
    classification_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    persistence_score: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_deviation_score: Mapped[float | None] = mapped_column(Float)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_priority: Mapped[str] = mapped_column(String(16), nullable=False)
    risk_reasons: Mapped[list] = mapped_column(JSON, nullable=False)
    evidence_summary: Mapped[str] = mapped_column(String(2000), nullable=False)
    recommended_review_action: Mapped[str] = mapped_column(String(1000), nullable=False)
    missing_context_sources: Mapped[list] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    detection: Mapped[ThermalDetection] = relationship(back_populates="risk_assessment")


class ThermalEvent(Base):
    __tablename__ = "thermal_events"
    __table_args__ = (Index("ix_thermal_events_time", "first_seen", "last_seen"), Index("ix_thermal_events_risk", "risk_priority"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    centroid_latitude: Mapped[float] = mapped_column(Float, nullable=False)
    centroid_longitude: Mapped[float] = mapped_column(Float, nullable=False)
    first_seen: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    detection_count: Mapped[int] = mapped_column(Integer, nullable=False)
    sensors_involved: Mapped[list] = mapped_column(JSON, nullable=False)
    max_frp: Mapped[float | None] = mapped_column(Float)
    mean_frp: Mapped[float | None] = mapped_column(Float)
    latest_classification: Mapped[str | None] = mapped_column(String(64))
    confidence: Mapped[float | None] = mapped_column(Float)
    persistence_score: Mapped[float | None] = mapped_column(Float)
    baseline_deviation_score: Mapped[float | None] = mapped_column(Float)
    risk_score: Mapped[float | None] = mapped_column(Float)
    risk_priority: Mapped[str | None] = mapped_column(String(16))
    nearest_verified_facility: Mapped[str | None] = mapped_column(String(255))
    land_cover: Mapped[str | None] = mapped_column(String(64))
    state: Mapped[str | None] = mapped_column(String(128))
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    detections: Mapped[list["EventDetection"]] = relationship(back_populates="event", cascade="all, delete-orphan")


class EventDetection(Base):
    __tablename__ = "event_detections"
    __table_args__ = (Index("ix_event_detections_event", "event_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("thermal_events.id"), nullable=False)
    detection_id: Mapped[int] = mapped_column(ForeignKey("thermal_detections.id"), unique=True, nullable=False)
    event: Mapped[ThermalEvent] = relationship(back_populates="detections")
    detection: Mapped[ThermalDetection] = relationship(back_populates="event_membership")

class EventReview(Base):
    __tablename__ = "event_reviews"
    __table_args__ = (Index("ix_event_reviews_event", "event_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("thermal_events.id"), nullable=False)
    original_class: Mapped[str | None] = mapped_column(String(64))
    reviewed_class: Mapped[str | None] = mapped_column(String(64))
    review_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewer: Mapped[str] = mapped_column(String(120), nullable=False)
    notes: Mapped[str | None] = mapped_column(String(4000))
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
