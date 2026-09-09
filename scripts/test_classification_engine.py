"""Print real stored examples for each deterministic rules_v1 class when available."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from sqlalchemy import select  # noqa: E402
from app.db.models import ThermalDetection  # noqa: E402
from app.db.session import SessionLocal, init_database  # noqa: E402
from app.services.classification_service import classify  # noqa: E402

TARGETS = ("industrial_fire", "persistent_industrial_heat", "mining_static_heat", "agricultural_burning", "forest_wildfire", "uncertain")


def main() -> None:
    init_database()
    found: set[str] = set()
    with SessionLocal() as db:
        rows = db.scalars(select(ThermalDetection).order_by(ThermalDetection.acq_date.desc())).all()
        for detection in rows:
            result = classify(db, detection)
            if result.predicted_class in found:
                continue
            found.add(result.predicted_class)
            print("DETECTION:", detection.id)
            print("PREDICTED CLASS:", result.predicted_class)
            print("CONFIDENCE:", result.confidence)
            print("ALL CLASS SCORES:", result.class_scores)
            print("REASON CODES:", result.reason_codes)
            if found == set(TARGETS):
                break
    for target in TARGETS:
        if target not in found:
            print(f"No real stored detection currently classified as {target}.")


if __name__ == "__main__":
    main()
