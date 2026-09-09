# Architecture

FastAPI owns ingestion, enrichment, persistence, events, reviews, and REST APIs. PostgreSQL/PostGIS-ready storage keeps raw detections immutable; derived weather, context, features, classification, risk, and events are linked evidence. Vite/React renders only backend event data. Alembic owns schema versioning.
