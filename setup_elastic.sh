#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

echo "=== Seeding Elasticsearch Catalog ==="

# 1. Activate virtual environment
if [ -d ".venv" ]; then
    echo "Activating virtual environment..."
    source .venv/bin/activate
else
    echo "Error: Virtual environment (.venv) not found. Run setup/installation first."
    exit 1
fi

# 2. Check for Elasticsearch credentials
if [ -z "$ELASTIC_URL" ] || [ -z "$ELASTIC_API_KEY" ]; then
    echo "ERROR: ELASTIC_URL or ELASTIC_API_KEY environment variables are missing."
    echo "Please set them in your terminal before running this script."
    echo "Example:"
    echo "  export ELASTIC_URL='https://your-elasticsearch-endpoint.es.gcp.cloud.es.io'"
    echo "  export ELASTIC_API_KEY='your-base64-api-key-here'"
    exit 1
fi

# 3. Run seeding script
python app/seed_data.py
