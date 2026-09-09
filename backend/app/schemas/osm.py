from pydantic import BaseModel, Field


class OsmFeature(BaseModel):
    osm_element_id: int
    osm_type: str
    name: str | None = None
    category: str
    latitude: float
    longitude: float
    tags: dict[str, str]
    distance_m: float
    source_endpoint: str


class OsmContextResponse(BaseModel):
    osm_status: str
    latitude: float
    longitude: float
    radius_m: int
    nearest_industrial_name: str | None = None
    nearest_industrial_type: str | None = None
    nearest_industrial_distance_m: float | None = None
    worldcover_status: str | None = None
    land_cover_code: int | None = None
    land_cover_name: str | None = None
    tile_name: str | None = None
    is_forest: bool | None = None
    is_cropland: bool | None = None
    is_built_up: bool | None = None
    is_water: bool | None = None
    is_natural_vegetation: bool | None = None
    sentinel_status: str | None = None
    sentinel_product_id: str | None = None
    sentinel_acquisition_datetime: str | None = None
    sentinel_cloud_cover: float | None = None
    sentinel_stac_item_url: str | None = None
    industrial_context_status: str | None = None
    nearest_verified_facility_name: str | None = None
    nearest_verified_facility_type: str | None = None
    nearest_verified_facility_distance_m: float | None = None
    facility_source: str | None = None
    facility_verified: bool | None = None
    persistence_score: float | None = None
    baseline_deviation_score: float | None = None
    baseline_status: str | None = None
    feature_values: dict | None = None
    feature_reasons: dict | None = None
    predicted_class: str | None = None
    classification_confidence: float | None = None
    class_scores: dict | None = None
    classification_reason_codes: dict | None = None
    risk_score: float | None = None
    risk_priority: str | None = None
    risk_reasons: list[str] | None = None
    evidence_summary: str | None = None
    recommended_review_action: str | None = None
    missing_context_sources: list[str] | None = None
    features: list[OsmFeature] = Field(default_factory=list)
