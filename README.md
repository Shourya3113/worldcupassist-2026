# WorldCupAssist 2026: World Cup Fan & Tourist Surge Planner

**WorldCupAssist 2026** is a smart, interactive fan portal and logistics co-pilot. Built using **Google Cloud Agent Builder** (Vertex AI Agent Builder) and **Elasticsearch Serverless** via the **Model Context Protocol (MCP)**, it helps fans plan transit, look up match schedules, and discover local spots (like restaurants, pubs, and fan zones) while avoiding crowd surges.

This project was built for the **Google Cloud Rapid Agent Hackathon (Elastic Track - 2026 World Cup Challenge)**.

---

## Architectural Layout
The system coordinates cloud-hosted agent brains with real-time Elasticsearch search and ES|QL aggregation APIs:

```
        +-----------------------------------------------+
        |              World Cup Fan Portal             |
        |                 (HTML/CSS/JS)                 |
        +-----------------------------------------------+
             |                                     ^
  (1) Directory|                          (3) Chat | (JSON response)
       Grid  v                                     v
  +------------------+                    +--------------------+
  |  FastAPI Proxy   |                    | Google Cloud       |
  |  (Local/Server)  |                    | Agent Builder      |
  +------------------+                    +--------------------+
          |                                         |
          | Queries                                 | Queries
          | Directory                               | Tools via MCP
          v                                         v
  +------------------------------------------------------------+
  |                  Elasticsearch Serverless                  |
  |                 (Hosted Index + MCP Server)                |
  +------------------------------------------------------------+
```

1. **World Cup Fan Portal**: A premium, responsive dashboard that lists World Cup matches and local stadium venues (with live surge ratings and transit status).
2. **FastAPI Proxy**: Exposes the match directory from Elasticsearch and passes conversation queries to Discovery Engine.
3. **Elastic Serverless (Agent Builder)**: Hosts an MCP server with tools like `search_worldcup_directory` and `check_surge_and_transit`.
4. **Google Cloud Agent Builder**: The Gemini agent that decides when to call search or ES|QL calculations to answer complex fan queries.

---

## Setup & Seeding

### 1. Set Up Elasticsearch Serverless
1. Create a free Serverless Elasticsearch project at [Elastic Cloud](https://cloud.elastic.co).
2. Note your **Elasticsearch Endpoint URL** and generate an **API Key** in the security settings.
3. Set them in your shell environment:
   ```bash
   export ELASTIC_URL="https://your-elasticsearch-endpoint.es.gcp.cloud.es.io"
   export ELASTIC_API_KEY="your-base64-api-key"
   ```
4. Run the seeding script to set up the index mappings and populate the matches and venues database:
   ```bash
   chmod +x setup_elastic.sh
   ./setup_elastic.sh
   ```

### 2. Configure Elastic MCP Server (Kibana)
1. Open your Elasticsearch Serverless project, and enable the **Agent Builder** from the Kibana UI.
2. Elastic automatically hosts an MCP server at:
   `https://<your-kibana-url>/api/agent_builder/mcp`
3. Define the following tools in the Kibana UI:
   - **`search_worldcup_directory`**: Searches the `worldcup-venues` index (using hybrid semantic search via ELSER if available).
   - **`check_surge_and_transit`**: Uses ES|QL to run queries (e.g. checking transit status by category or stadium).

### 3. Connect Google Cloud Agent Builder via MCP
1. Open the **Google Cloud Console** and navigate to **Agent Builder**.
2. Create a new **Chat Agent** (utilizing Gemini models).
3. Under **Tools / Extensions**, create a new Extension of type **Model Context Protocol (MCP)**.
4. Enter your Kibana MCP endpoint URL:
   `https://<your-kibana-url>/api/agent_builder/mcp`
5. Under headers, add authentication:
   `Authorization: ApiKey <your-elastic-api-key>`
6. Save the extension. The Google Cloud Agent immediately gets access to all defined search and analytics tools.

### 4. Launch the Local Storefront
1. Set up your Google Cloud Credentials in your terminal:
   ```bash
   export GCP_PROJECT_ID="your-project-id"
   export GCP_DATA_STORE_ID="your-agent-datastore-id"
   export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your-service-account-key.json"
   ```
   *(Note: If these variables are not set, the storefront automatically launches in **Local Simulation Mode**, allowing you to preview the chat and catalog queries locally without connecting to Google Cloud Billing).*
2. Start the server:
   ```bash
   chmod +x run.sh
   ./run.sh
   ```
3. Open **[http://localhost:8000](http://localhost:8000)** in your browser!

---

## Core Capabilities to Verify

- **Interactive Matches Grid**: Displays scheduled group matches (e.g. USA vs England, Mexico vs Argentina) and nearby businesses.
- **AI Logistics Co-Pilot**: Open the chat drawer in the bottom right corner.
  - Ask: *"Suggest a restaurant near Estadio Azteca where I can avoid crowd surges."* The co-pilot queries Elasticsearch, filters out high-surge spots, and recommends *El Mariachi Cantina* (Low Surge).
  - Ask: *"Are there any transit delays around MetLife Stadium?"* The co-pilot runs an index lookup and warns you about the Secaucus Junction train boarding queues.
