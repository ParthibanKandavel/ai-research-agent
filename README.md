# 🕵️ Autonomous Web & Video Research Agent

An autonomous, tool-calling **AI Research & Data Consolidation Agent** that plans multi-angle web and video queries, discovers relevant PDFs, articles, and YouTube sessions, filters out noise via LLM reasoning, and stores a deduplicated catalog in **DuckDB**.

🔗 **Live Interactive App:** [Launch Streamlit Demo](https://we-the-leaders-annamalai-ips.streamlit.app/) *(Note: Allow ~30s cold start if the free cloud instance is waking up)*

---

## 🏗️ Agentic Architecture & Workflow

```text
[User Research Topic / Entity]
       │
       ▼
[Agent Brain: Gemini 3.5 Flash-Lite (Function Calling)]
       ├──► Tool 1: search_web_and_docs() ──► DuckDuckGo Search (Articles, Reports, PDFs)
       ├──► Tool 2: search_videos()       ──► yt-dlp Metadata Engine (Speeches, Panels, Interviews)
       └──► Tool 3: save_resource()       ──► Relevance Filtering + DuckDB Deduplication
       │
       ▼
[DuckDB Catalog (PRIMARY KEY = url)] ──► [Streamlit Dashboard & CSV Export]
```

---

## 🛠️ Tech Stack
* **Agent Orchestration & Tool Calling:** `Google GenAI SDK` (`gemini-3.5-flash-lite` with automatic `gemini-2.5-flash-lite` fallback)
* **Web & Document Discovery:** `ddgs` (DuckDuckGo Search API — zero API key required)
* **Video Metadata Extraction:** `yt-dlp` (extracts YouTube titles, channels, and URLs without YouTube Data API quotas)
* **Analytical Storage & Deduplication:** `DuckDB` (enforces `url VARCHAR PRIMARY KEY` with `INSERT OR IGNORE` idempotency)
* **Frontend & Export:** `Streamlit Community Cloud` (live tool-execution trace, resource-type filters, and one-click CSV download)

---

## 📂 Repository Structure
```text
ai-research-agent/
├── agent.py                   # Autonomous tool-calling research & deduplication engine
├── app.py                     # Interactive Streamlit dashboard with live execution logs
├── research_catalog.duckdb    # Pre-populated DuckDB knowledge catalog
└── requirements.txt           # Python dependencies
```

---

## 🧠 Key Engineering Highlights
1. **Autonomous Multi-Step Planning:** Rather than running a single static search, the agent generates multiple targeted queries (e.g., general overview, `filetype:pdf` document lookups, and video interviews) based on intermediate results.
2. **Idempotent ELT Storage:** All discovered resources are written into DuckDB using the normalized URL as a primary key (`INSERT OR IGNORE`), ensuring repeated agent runs never create duplicate records.
3. **Resilient Inference:** Built-in model fallback automatically switches to a secondary Gemini Flash-Lite model if transient free-tier traffic spikes (`503 UNAVAILABLE`) occur.

---

## 🚀 How to Run Locally
1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd ai-research-agent
   ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Set your free Gemini API key:**
   ```bash
   export GEMINI_API_KEY="your_api_key_here"
   ```
4. **Run the CLI agent or launch the web dashboard:**
   ```bash
   python agent.py
   streamlit run app.py
   ```
