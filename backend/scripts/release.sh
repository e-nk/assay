#!/bin/sh
# Railway pre-deploy command for the api service. Runs once per deploy,
# before the new version takes traffic. Every step is safe to repeat.
set -eu

echo "release: applying database migrations"
alembic upgrade head

echo "release: checking the job queue schema"
python scripts/ensure_queue_schema.py

echo "release: seeding the question bank"
assay seed-questions

echo "release: done"
