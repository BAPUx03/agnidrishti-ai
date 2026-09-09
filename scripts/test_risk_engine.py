"""Print real stored cases for risk assessment; missing evidence classes are never fabricated."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from sqlalchemy import select  # noqa: E402
from app.db.models import ThermalDetection  # noqa: E402
from app.db.session import SessionLocal, init_database  # noqa: E402
from app.services.classification_service import classify  # noqa: E402
from app.services.risk_service import assess_risk  # noqa: E402


def print_case(label, detection, risk):
    print(label, "| detection=", detection.id)
    print("CLASS:", detection.classification_record.predicted_class if detection.classification_record else "unknown")
    print("RISK:", risk.risk_score, risk.risk_priority)
    print("REASONS:", risk.risk_reasons)
    print("EVIDENCE:", risk.evidence_summary)
    print("MISSING CONTEXT:", risk.missing_context_sources)


def main() -> None:
    init_database()
    desired = {"industrial_fire": None, "persistent_normal": None, "persistent_abnormal": None, "forest_wildfire": None, "uncertain": None}
    with SessionLocal() as db:
        for detection in db.scalars(select(ThermalDetection).order_by(ThermalDetection.acq_date.desc())).all():
            classification = classify(db, detection)
            risk = assess_risk(db, detection)
            if classification.predicted_class == "industrial_fire" and desired["industrial_fire"] is None: desired["industrial_fire"] = (detection, risk)
            if classification.predicted_class == "persistent_industrial_heat":
                if risk.baseline_deviation_score is not None and risk.baseline_deviation_score >= 60 and desired["persistent_abnormal"] is None: desired["persistent_abnormal"] = (detection, risk)
                if (risk.baseline_deviation_score is None or risk.baseline_deviation_score < 60) and desired["persistent_normal"] is None: desired["persistent_normal"] = (detection, risk)
            if classification.predicted_class == "forest_wildfire" and desired["forest_wildfire"] is None: desired["forest_wildfire"] = (detection, risk)
            if classification.predicted_class == "uncertain" and desired["uncertain"] is None: desired["uncertain"] = (detection, risk)
        for label, pair in desired.items():
            if pair: print_case(label, *pair)
            else: print(label, ": no qualifying real stored case.")


if __name__ == "__main__":
    main()
