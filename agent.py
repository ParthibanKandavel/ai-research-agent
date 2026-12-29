import os
import time
import duckdb
import pandas as pd
from ddgs import DDGS
import yt_dlp
from google import genai
from google.genai import types
from google.genai import errors

DB_PATH = "research_catalog.duckdb"
MODELS_TO_TRY = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]

def init_db():
    con = duckdb.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS consolidated_resources (
            topic VARCHAR,
            url VARCHAR PRIMARY KEY,
            title VARCHAR,
            resource_type VARCHAR,
            source_channel VARCHAR,
            summary VARCHAR,
            discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    con.close()

def run_research_agent(topic: str, api_key: str, status_callback=None) -> str:
    """Runs an autonomous tool-calling agent to gather and deduplicate web docs and videos."""
    init_db()
    client = genai.Client(api_key=api_key)
    con = duckdb.connect(DB_PATH)

    def log(msg: str):
        print(msg)
        if status_callback:
            status_callback(msg)

    # --- TOOL 1: Web & PDF Document Search ---
    def search_web_and_docs(query: str, max_results: int = 8) -> list[dict]:
        """Searches the web for articles, press releases, and PDF documents matching the query."""
        log(f"🔎 Searching web & documents for: '{query}'...")
        results = []
        try:
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("href", ""),
                        "snippet": r.get("body", "")
                    })
        except Exception as e:
            log(f"⚠️ Web search warning: {e}")
        return results

    # --- TOOL 2: YouTube Video Search ---
    def search_videos(query: str, max_results: int = 8) -> list[dict]:
        """Searches YouTube for videos, speeches, and interviews matching the query."""
        log(f"🎥 Searching YouTube videos for: '{query}'...")
        ydl_opts = {"quiet": True, "extract_flat": True, "no_warnings": True}
        videos = []
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(f"ytsearch{max_results}:{query}", download=False)
                for entry in info.get("entries", []):
                    vid_id = entry.get("id")
                    if vid_id:
                        videos.append({
                            "title": entry.get("title", ""),
                            "url": f"https://youtube.com{vid_id}",
                            "channel": entry.get("uploader", "Unknown")
                        })
        except Exception as e:
            log(f"⚠️ Video search warning: {e}")
        return videos

    # --- TOOL 3: Deduplicated Storage in DuckDB ---
    def save_resource(url: str, title: str, resource_type: str, source_channel: str, summary: str) -> str:
        """Saves a verified, relevant resource into DuckDB.
        resource_type must be one of: 'video', 'document', or 'article'."""
        if not url or not url.startswith("http"):
            return "Skipped invalid URL."
        clean_type = resource_type.lower().strip()
        if clean_type not in ("video", "document", "article"):
            clean_type = "document" if url.lower().endswith(".pdf") else "article"

        con.execute(
            """
            INSERT OR IGNORE INTO consolidated_resources
            (topic, url, title, resource_type, source_channel, summary)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [topic, url.strip(), title.strip(), clean_type, source_channel.strip(), summary.strip()]
        )
        return f"Saved [{clean_type}]: {title}"

    prompt = f"""You are an autonomous AI Research & Data Consolidation Agent.
Your objective is to discover, verify, and consolidate all relevant online documents (PDFs, reports, articles) and video links (YouTube speeches, interviews, panel discussions) for the topic:
"{topic}"

Execute this workflow systematically:
1. Call `search_web_and_docs` at least twice using varied queries (e.g., general overview + targeted `"filetype:pdf"` or `"document"` or `"conclave"` queries).
2. Call `search_videos` at least twice using varied queries (e.g., full speeches, interviews, event sessions).
3. Carefully evaluate every returned result. Discard clickbait, unrelated topics, or duplicate links.
4. For every genuinely relevant item, call `save_resource` with a concise 1-sentence factual summary and accurate `resource_type` ('video', 'document', or 'article').
5. Once all relevant items are saved, provide a clean executive summary organized by Videos, Documents, and Articles."""

    final_report = ""
    for model_name in MODELS_TO_TRY:
        try:
            log(f"🤖 Agent planning & executing tools using {model_name}...")
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    tools=[search_web_and_docs, search_videos, save_resource],
                    temperature=0.0
                )
            )
            final_report = response.text or "Consolidation complete."
            break
        except errors.ServerError:
            log(f"⏳ {model_name} busy, switching to fallback model...")
            time.sleep(2)

    con.close()
    return final_report

def get_catalog_df(topic: str = None) -> pd.DataFrame:
    init_db()
    con = duckdb.connect(DB_PATH, read_only=True)
    if topic:
        df = con.execute(
            "SELECT resource_type, title, source_channel, url, summary, discovered_at FROM consolidated_resources WHERE topic = ? ORDER BY resource_type, discovered_at DESC",
            [topic]
        ).df()
    else:
        df = con.execute(
            "SELECT topic, resource_type, title, source_channel, url, summary, discovered_at FROM consolidated_resources ORDER BY discovered_at DESC"
        ).df()
    con.close()
    return df

if __name__ == "__main__":
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise ValueError("Set GEMINI_API_KEY first: export GEMINI_API_KEY='your_key'")
    report = run_research_agent("We the Leaders Annamalai", api_key=key)
    print("\n=== AGENT SUMMARY ===\n")
    print(report)
    df = get_catalog_df("We the Leaders Annamalai")
    df.to_csv("we_the_leaders_links.csv", index=False)
    print(f"\nSaved {len(df)} unique records to DuckDB and we_the_leaders_links.csv")
