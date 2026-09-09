"""Print explainable features for real stored evidence cases; never fabricates history."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from sqlalchemy import select  # noqa: E402
from app.db.models import ThermalDetection  # noqa: E402
from app.db.session import SessionLocal, init_database  # noqa: E402
from app.services.feature_engine import calculate_features  # noqa: E402


def show_case(db, label, candidates):
    detection = next((row for row in candidates if row is not None), None)
    if not detection:
        print(f"{label}: no qualifying stored FIRMS detection available.")
        return
    result = calculate_features(db, detection)
    print(f"{label} | detection={detection.id}")
    print("FEATURE VALUES:", result.feature_values)
    print("SCORE COMPONENTS:", result.feature_reasons)
    print("PERSISTENCE:", result.persistence_score, "BASELINE:", result.baseline_status, result.baseline_deviation_score)


def main() -> None:
    init_database()
    with SessionLocal() as db:
        rows = db.scalars(select(ThermalDetection).order_by(ThermalDetection.acq_date.desc())).all()
        show_case(db, "Repeated refinery/persistent heat case", (row for row in rows if row.facility_verified))
        show_case(db, "Isolated hotspot case", (row for row in rows if row.nearest_verified_facility_distance_m is None))
        show_case(db, "Forest/cropland case", (row for row in rows if row.is_forest or row.is_cropland))
        show_case(db, "Insufficient-history case", rows)


if __name__ == "__main__":
    main()
