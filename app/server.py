import os
import logging
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from elasticsearch import Elasticsearch

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="WorldCupAssist 2026: World Cup Logistics Portal")

# State & Configuration
ELASTIC_URL = os.environ.get("ELASTIC_URL")
ELASTIC_API_KEY = os.environ.get("ELASTIC_API_KEY")

GCP_PROJECT_ID = os.environ.get("GCP_PROJECT_ID")
GCP_LOCATION = os.environ.get("GCP_LOCATION", "global")
GCP_DATA_STORE_ID = os.environ.get("GCP_DATA_STORE_ID")

# Check if Google Credentials are set
has_gcp = bool(GCP_PROJECT_ID and GCP_DATA_STORE_ID and os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"))

# Initialize clients
es_client = None
if ELASTIC_URL and ELASTIC_API_KEY:
    try:
        es_client = Elasticsearch(ELASTIC_URL, api_key=ELASTIC_API_KEY)
        logger.info("Successfully connected to Elasticsearch for World Cup directory queries.")
    except Exception as e:
        logger.error(f"Failed to connect to Elasticsearch: {e}")

# Mount static folder
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = "-"

@app.get("/")
def read_root():
    """Serves the main World Cup Fan Portal landing page."""
    index_path = os.path.join(static_dir, "index.html")
    if not os.path.exists(index_path):
        return {"message": "Server is running. Frontend static files are not yet created."}
    return FileResponse(index_path)

@app.get("/api/config")
def get_config():
    """Returns the current connection configurations."""
    return {
        "elasticsearch_connected": es_client is not None,
        "gcp_agent_builder_active": has_gcp,
        "mode": "Google Cloud Agent Builder (Active)" if has_gcp else "Local Simulation Mode (Passive)"
    }

@app.get("/api/directory")
def get_directory():
    """Queries and returns the match schedules and local venues indexed in Elasticsearch."""
    if not es_client:
        return {"items": []}
    
    try:
        res = es_client.search(
            index="worldcup-venues",
            query={"match_all": {}},
            size=50
        )
        items = [hit["_source"] for hit in res["hits"]["hits"]]
        return {"items": items}
    except Exception as e:
        logger.error(f"Error querying World Cup directory from ES: {e}")
        return {"items": []}

@app.post("/api/chat")
def api_chat(req: ChatRequest):
    """Proxies user message to Google Cloud Agent Builder or uses local simulation if credentials aren't set."""
    if not req.message:
        raise HTTPException(status_code=400, detail="Empty message received")

    # Mode 1: Real GCP Agent Builder Connection
    if has_gcp:
        try:
            from google.cloud import discoveryengine_v1beta as discoveryengine
            
            client = discoveryengine.ConversationalSearchServiceClient()
            parent = f"projects/{GCP_PROJECT_ID}/locations/{GCP_LOCATION}/collections/default_collection/dataStores/{GCP_DATA_STORE_ID}"
            
            conv_id = req.conversation_id or "-"
            if conv_id != "-" and not conv_id.startswith("projects/"):
                conv_name = f"{parent}/conversations/{conv_id}"
            else:
                conv_name = conv_id if conv_id.startswith("projects/") else f"{parent}/conversations/-"

            logger.info(f"Routing request to GCP Agent Builder: {conv_name}")
            
            request = discoveryengine.ConverseConversationRequest(
                name=conv_name,
                query=discoveryengine.TextInput(input=req.message)
            )
            
            response = client.converse_conversation(request=request)
            
            return {
                "reply": response.reply.reply,
                "conversation_id": response.conversation.name,
                "mode": "gcp"
            }
        except Exception as e:
            logger.error(f"GCP Agent Builder Converse API call failed: {e}. Falling back to simulation.")
            pass

    # Mode 2: Local Simulation Mode (queries Elasticsearch and replies as WorldCupAssist)
    logger.info("Running chat in local simulation mode...")
    reply = "Hello! I am WorldCupAssist, your World Cup 2026 Logistics Coordinator. How can I help you plan your journey today?"
    
    msg = req.message.lower()
    
    if es_client:
        try:
            # Query ES to find matches or local logistics
            search_res = es_client.search(
                index="worldcup-venues",
                query={"match": {"all_fields": req.message}},
                size=5
            )
            hits = search_res["hits"]["hits"]
            if hits:
                items = [hit["_source"] for hit in hits]
                reply = f"Here is what I found in our World Cup directory matching your query:\n"
                for item in items:
                    if item["type"] == "match":
                        reply += f"\n🏆 **{item['teams']}** (Match)\n  📅 Date: {item['date']} | ⏰ Time: {item['time']}\n  📍 Venue: {item['venue']} ({item['city']})\n  _{item['description']}_\n"
                    else:
                        transit_alert = "🚨 Congested / Delayed" if item["transit_status"] != "normal" else "✅ Normal Operations"
                        surge_alert = "🔥 High Crowd Surge" if item["surge_level"] == "high" else "🟢 Low/Medium Crowds"
                        reply += f"\n📍 **{item['name']}** ({item['category'].replace('_', ' ').title()})\n  Stadium: {item['stadium']} | Proximity: {item['location']}\n  Transit: {transit_alert} | Surge Level: {surge_alert}\n  _{item['description']}_\n"
            else:
                reply = "I couldn't find any match or logistics information matching your request. Let me know if you want to look up a different city or venue!"
        except Exception as e:
            logger.error(f"Error querying ES in simulation: {e}")
            reply = "I'm having trouble querying the World Cup directory right now. Please let me know what you need, and I'll do my best!"
    else:
        # Static mock answers if ES is not connected
        if "metlife" in msg or "new york" in msg or "jersey" in msg:
            reply = "MetLife Stadium will host USA vs England on June 12, 2026. Nearby, you'll find the MetLife Fan Zone (High Surge) and The Gridiron Tavern (Medium Surge, Shuttle Service active)."
        elif "sofi" in msg or "los angeles" in msg:
            reply = "SoFi Stadium hosts Brazil vs Spain on June 18, 2026. Recommended: Use the SoFi Transit Shuttle Hub (every 5 mins) to avoid congestion on Hollywood Blvd."
        elif "azteca" in msg or "mexico" in msg:
            reply = "Estadio Azteca hosts Mexico vs Argentina on June 14, 2026. Note: The Azteca Light Rail Terminal will be heavily congested post-match. We recommend dinner at El Mariachi Cantina to wait out the surge."

    mock_id = req.conversation_id if req.conversation_id and req.conversation_id != "-" else "mock-wc-session-987"
    
    return {
        "reply": reply,
        "conversation_id": mock_id,
        "mode": "simulation"
    }

# Mount static folder
app.mount("/static", StaticFiles(directory=static_dir), name="static")
