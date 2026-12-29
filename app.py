import os
import streamlit as st
from agent import run_research_agent, get_catalog_df

st.set_page_config(page_title="Autonomous AI Research Agent", page_icon="🕵️", layout="wide")

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    try:
        api_key = st.secrets.get("GEMINI_API_KEY")
    except Exception:
        api_key = None

if not api_key:
    st.error("Missing GEMINI_API_KEY. Set it in environment variables or Streamlit Secrets.")
    st.stop()

st.title("🕵️ Autonomous Web & Video Research Agent")
st.caption("Powered by Gemini Function Calling, DuckDuckGo Search, yt-dlp & DuckDB")

with st.sidebar:
    st.header("Agent Configuration")
    topic_input = st.text_input("Research Topic / Entity:", value="We the Leaders Annamalai")
    run_btn = st.button("🚀 Run Research Agent", type="primary", use_container_width=True)
    st.divider()
    st.markdown("""
    **How it works:**
    1. **Plans** multi-angle web & video queries
    2. **Calls Tools** (`ddgs` & `yt-dlp`) autonomously
    3. **Filters** irrelevant noise via LLM reasoning
    4. **Deduplicates** links into **DuckDB** (`PRIMARY KEY = url`)
    """)

if run_btn and topic_input.strip():
    with st.status("Agent is browsing the web & consolidating links...", expanded=True) as status:
        report = run_research_agent(
            topic=topic_input.strip(),
            api_key=api_key,
            status_callback=lambda msg: st.write(msg)
        )
        status.update(label="Research & Consolidation Complete!", state="complete", expanded=False)

    st.subheader("📋 Executive Synthesis")
    st.markdown(report)

st.divider()
st.subheader("🗄️ Consolidated DuckDB Knowledge Catalog")

df = get_catalog_df()
if df.empty:
    st.info("No resources consolidated yet. Click **Run Research Agent** in the sidebar to start.")
else:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Unique Links", len(df))
    col2.metric("Videos", int((df["resource_type"] == "video").sum()))
    col3.metric("Documents (PDFs)", int((df["resource_type"] == "document").sum()))
    col4.metric("Articles", int((df["resource_type"] == "article").sum()))

    filter_type = st.multiselect(
        "Filter by Resource Type:",
        options=["video", "document", "article"],
        default=["video", "document", "article"]
    )
    filtered_df = df[df["resource_type"].isin(filter_type)]

    st.dataframe(
        filtered_df,
        column_config={"url": st.column_config.LinkColumn("Resource URL")},
        use_container_width=True,
        hide_index=True
    )

    csv_data = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Consolidated CSV",
        data=csv_data,
        file_name="consolidated_research_links.csv",
        mime="text/csv"
    )
