#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

echo "=== Aura Retail Storefront Startup Script ==="

# 1. Activate virtual environment
if [ -d ".venv" ]; then
    echo "Activating virtual environment..."
    source .venv/bin/activate
else
    echo "Error: Virtual environment (.venv) not found. Please verify python dependencies are installed."
    exit 1
fi

# 2. Check for GCP Credentials and warn if missing
if [ -z "$GCP_PROJECT_ID" ] || [ -z "$GCP_DATA_STORE_ID" ] || [ -z "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
    echo "------------------------------------------------------------------------"
    echo "NOTICE: Google Cloud credentials not fully configured."
    echo "The storefront chat assistant will launch in 'Local Simulation Mode'."
    echo "It will mock conversational responses and query your Elasticsearch index."
    echo ""
    echo "To connect to your live Google Cloud Agent Builder, configure:"
    echo "  export GCP_PROJECT_ID='your-gcp-project-id'"
    echo "  export GCP_DATA_STORE_ID='your-agent-builder-datastore-id'"
    echo "  export GOOGLE_APPLICATION_CREDENTIALS='/path/to/key.json'"
    echo "------------------------------------------------------------------------"
    echo ""
fi

# 3. Start FastAPI server
echo "Starting FastAPI storefront server..."
python -m uvicorn app.server:app --host 0.0.0.0 --port 8000 --reload
