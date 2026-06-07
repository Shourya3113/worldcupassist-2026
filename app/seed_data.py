import os
import sys
import json
import logging
from elasticsearch import Elasticsearch

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Sample World Cup 2026 Dataset (Matches & Venues)
SAMPLE_WORLDCUP_DATA = [
    # --- Matches ---
    {
        "id": "M101",
        "type": "match",
        "teams": "USA vs England",
        "date": "2026-06-12",
        "time": "20:00 EST",
        "venue": "MetLife Stadium",
        "city": "New York/New Jersey",
        "description": "Opening group stage match for USA in Group A. Expected high spectator surge. Heavy security and transit protocols in place.",
        "category": "match"
    },
    {
        "id": "M102",
        "type": "match",
        "teams": "Mexico vs Argentina",
        "date": "2026-06-14",
        "time": "17:00 CST",
        "venue": "Estadio Azteca",
        "city": "Mexico City",
        "description": "Highly anticipated Latin American derby in Group B. Massive tourist surge expected in the city center and transit arteries.",
        "category": "match"
    },
    {
        "id": "M103",
        "type": "match",
        "teams": "Canada vs France",
        "date": "2026-06-15",
        "time": "19:00 EST",
        "venue": "BMO Field",
        "city": "Toronto",
        "description": "Group C opening match, bringing thousands of European fans into downtown Toronto. High public transit utilization expected.",
        "category": "match"
    },
    {
        "id": "M104",
        "type": "match",
        "teams": "Brazil vs Spain",
        "date": "2026-06-18",
        "time": "20:00 PST",
        "venue": "SoFi Stadium",
        "city": "Los Angeles",
        "description": "Blockbuster match in Group D. Expected to draw high celebrity and tourist crowds. Special stadium shuttles active.",
        "category": "match"
    },
    # --- Local Venues & Logistics near MetLife Stadium ---
    {
        "id": "V201",
        "type": "venue",
        "name": "MetLife Plaza Fan Zone",
        "category": "fan_zone",
        "location": "MetLife Stadium (East Rutherford)",
        "stadium": "MetLife Stadium",
        "surge_level": "high",
        "transit_status": "congested",
        "description": "Official outdoor fan zone outside MetLife Stadium. Features giant screens, food stalls, sponsor events, and concerts. Heavy foot traffic."
    },
    {
        "id": "V202",
        "type": "venue",
        "name": "The Gridiron Tavern",
        "category": "restaurant",
        "location": "1.5 miles from MetLife Stadium",
        "stadium": "MetLife Stadium",
        "surge_level": "medium",
        "transit_status": "normal",
        "description": "Classic American sports bar and grill serving burgers and local crafts. Private match-day shuttles to MetLife Stadium run every 15 minutes."
    },
    {
        "id": "V203",
        "type": "venue",
        "name": "Secaucus Junction Transit Hub",
        "category": "transit",
        "location": "Secaucus, NJ",
        "stadium": "MetLife Stadium",
        "surge_level": "high",
        "transit_status": "delayed",
        "description": "Major railway hub connecting NY Penn Station to MetLife Stadium event trains. Expect 20-30 minute passenger boarding delays on match days."
    },
    # --- Local Venues & Logistics near Estadio Azteca ---
    {
        "id": "V204",
        "type": "venue",
        "name": "El Mariachi Cantina",
        "category": "restaurant",
        "location": "Centro Histórico (12 miles from Azteca)",
        "stadium": "Estadio Azteca",
        "surge_level": "low",
        "transit_status": "normal",
        "description": "Traditional Mexican restaurant famous for street tacos, guacamole, and mezcal flights. Quiet atmosphere, perfect to avoid stadium crowd surges."
    },
    {
        "id": "V205",
        "type": "venue",
        "name": "Azteca Light Rail Terminal",
        "category": "transit",
        "location": "Directly outside Estadio Azteca",
        "stadium": "Estadio Azteca",
        "surge_level": "high",
        "transit_status": "congested",
        "description": "Primary light rail connection serving Estadio Azteca. Heavy boarding queues and congestion post-match. Bus shuttles recommended."
    },
    # --- Local Venues & Logistics near BMO Field ---
    {
        "id": "V206",
        "type": "venue",
        "name": "The Maple Leaf Pub",
        "category": "restaurant",
        "location": "Downtown Toronto (1.2 miles from BMO Field)",
        "stadium": "BMO Field",
        "surge_level": "low",
        "transit_status": "normal",
        "description": "Cozy traditional sports pub offering poutine, pilsners, and Canadian hospitality. Currently low crowd density, walkable to stadium."
    },
    # --- Local Venues & Logistics near SoFi Stadium ---
    {
        "id": "V207",
        "type": "venue",
        "name": "SoFi Transit Shuttle Hub",
        "category": "transit",
        "location": "Hawthorne Metro Station / SoFi Stadium Link",
        "stadium": "SoFi Stadium",
        "surge_level": "medium",
        "transit_status": "normal",
        "description": "Dedicated shuttle bus transit loop linking the LA Metro lines directly to SoFi Stadium. Smooth boarding, buses run every 5 minutes."
    },
    {
        "id": "V208",
        "type": "venue",
        "name": "Hollywood Boulevard Fan Lounge",
        "category": "restaurant",
        "location": "Hollywood, Los Angeles (10 miles from SoFi)",
        "stadium": "SoFi Stadium",
        "surge_level": "high",
        "transit_status": "congested",
        "description": "Popular fan gathering lounge featuring live giant screenings and Spanish tapas. Expect long wait times for tables and heavy vehicle traffic."
    }
]

def get_elastic_client() -> Elasticsearch:
    """Creates an Elasticsearch client using environment configuration."""
    url = os.environ.get("ELASTIC_URL")
    api_key = os.environ.get("ELASTIC_API_KEY")

    if not url or not api_key:
        logger.error("Missing ELASTIC_URL or ELASTIC_API_KEY environment variables.")
        print("\n[ERROR] Environment variables are missing! Set them in your shell:")
        print("  export ELASTIC_URL='https://your-elasticsearch-endpoint.es.gcp.cloud.es.io'")
        print("  export ELASTIC_API_KEY='your-base64-api-key-here'\n")
        sys.exit(1)

    logger.info(f"Connecting to Elasticsearch instance at: {url}")
    return Elasticsearch(url, api_key=api_key)

def seed_database():
    """Sets up mappings, ingest pipelines, and loads World Cup data into Elasticsearch."""
    es = get_elastic_client()

    index_name = "worldcup-venues"
    pipeline_name = "elser-ingest-pipeline"

    # Step 1: Check if ELSER model is deployed and active
    logger.info("Checking ELSER model deployment status...")
    elser_supported = True
    try:
        model_stats = es.perform_request("GET", "/_ml/trained_models/.elser_model_2/_stats")
        stats_list = model_stats.get("trained_model_stats", [])
        if not stats_list:
            elser_supported = False
        else:
            state = stats_list[0].get("deployment_stats", {}).get("state")
            if state != "started":
                logger.warning(f"ELSER model is in state '{state}', not 'started'.")
                elser_supported = False
    except Exception as e:
        logger.warning(f"ELSER model status check failed (likely not downloaded/deployed on this tier): {e}")
        elser_supported = False

    # Step 2: Attempt to create an ELSER inference pipeline if supported
    if elser_supported:
        try:
            es.ingest.put_pipeline(
                id=pipeline_name,
                processors=[
                    {
                        "inference": {
                            "model_id": ".elser_model_2",
                            "input_output": [
                                {
                                    "input_field": "all_fields",
                                    "output_field": "ml.tokens"
                                }
                            ]
                        }
                    }
                ]
            )
            logger.info(f"Successfully configured ingest pipeline: {pipeline_name}")
        except Exception as e:
            logger.warning(f"Failed to create ELSER pipeline: {e}")
            elser_supported = False
    else:
        logger.info("Proceeding with standard text indexing (no ML embeddings).")

    # Step 3: Define index mappings
    mappings = {
        "properties": {
            "id": {"type": "keyword"},
            "type": {"type": "keyword"},
            "teams": {"type": "text", "copy_to": "all_fields"},
            "date": {"type": "date", "format": "yyyy-MM-dd"},
            "time": {"type": "keyword"},
            "venue": {"type": "text", "copy_to": "all_fields"},
            "city": {"type": "keyword", "copy_to": "all_fields"},
            "name": {"type": "text", "copy_to": "all_fields"},
            "category": {"type": "keyword"},
            "location": {"type": "text", "copy_to": "all_fields"},
            "stadium": {"type": "keyword"},
            "surge_level": {"type": "keyword"},
            "transit_status": {"type": "keyword"},
            "description": {"type": "text", "copy_to": "all_fields"},
            "all_fields": {"type": "text"}
        }
    }

    # If ELSER is supported, append the sparse vector field mapping
    if elser_supported:
        mappings["properties"]["ml"] = {
            "properties": {
                "tokens": {"type": "sparse_vector"}
            }
        }

    # Step 4: Delete existing index if it exists, and create new one
    try:
        if es.indices.exists(index=index_name):
            logger.info(f"Deleting existing index '{index_name}'...")
            es.indices.delete(index=index_name)

        logger.info(f"Creating index '{index_name}'...")
        index_args = {
            "index": index_name,
            "mappings": mappings
        }
        if elser_supported:
            index_args["settings"] = {
                "default_pipeline": pipeline_name
            }

        es.indices.create(**index_args)
        logger.info("Index created successfully.")
    except Exception as e:
        logger.error(f"Error creating index: {e}")
        sys.exit(1)

    # Step 5: Index World Cup data
    logger.info(f"Indexing {len(SAMPLE_WORLDCUP_DATA)} matches and venues...")
    for doc in SAMPLE_WORLDCUP_DATA:
        # Construct all_fields representation for semantic/text indexing
        if doc["type"] == "match":
            doc["all_fields"] = f"Match: {doc['teams']}. Date: {doc['date']} at {doc['time']}. Venue: {doc['venue']} in {doc['city']}. Description: {doc['description']}"
        else:
            doc["all_fields"] = f"Local Venue: {doc['name']} ({doc['category']}). Proximity: {doc['location']} near {doc['stadium']}. Current tourist surge: {doc['surge_level']}. Transit state: {doc['transit_status']}. Description: {doc['description']}"
            
        try:
            es.index(index=index_name, id=doc["id"], document=doc)
            logger.info(f"Indexed {doc['type']}: {doc.get('teams') or doc.get('name')} ({doc['id']})")
        except Exception as e:
            logger.error(f"Failed to index {doc['id']}: {e}")

    # Refresh index
    es.indices.refresh(index=index_name)

    # Step 6: Verify indexing with a test search
    logger.info("Verifying database query...")
    try:
        test_search = es.search(
            index=index_name,
            query={"match": {"all_fields": "MetLife Stadium sports bar"}}
        )
        hits = test_search["hits"]["hits"]
        print("\n=== World Cup Data Seeding Complete! ===")
        print(f"Total documents indexed in '{index_name}': {es.count(index=index_name)['count']}")
        print("\nTest Search Result for 'MetLife Stadium sports bar':")
        for hit in hits:
            source = hit["_source"]
            print(f" - [{source['id']}] {source.get('teams') or source.get('name')} - Type: {source['type']} (Surge: {source.get('surge_level', 'N/A')})")
        print("========================================\n")
    except Exception as e:
        logger.error(f"Verification query failed: {e}")

if __name__ == "__main__":
    seed_database()
