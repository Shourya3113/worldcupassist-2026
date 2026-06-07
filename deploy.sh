#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

echo "=== Google Cloud Run Deployer ==="

# 1. Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo "ERROR: Google Cloud SDK (gcloud) is not installed."
    echo "Please install it from: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# 2. Check if variables are set
if [ -z "$ELASTIC_URL" ] || [ -z "$ELASTIC_API_KEY" ]; then
    echo "ERROR: ELASTIC_URL or ELASTIC_API_KEY environment variables are missing."
    echo "These are needed to connect the deployed server to your Elasticsearch database."
    exit 1
fi

# 3. Deploy to Cloud Run
# This will upload the code, build the container, and deploy it to a public URL.
echo "Deploying to Google Cloud Run..."
gcloud run deploy worldcupassist-2026 \
  --source . \
  --platform managed \
  --allow-unauthenticated \
  --region us-central1 \
  --set-env-vars ELASTIC_URL="$ELASTIC_URL",ELASTIC_API_KEY="$ELASTIC_API_KEY"

echo "=== Deployment Successful! ==="
