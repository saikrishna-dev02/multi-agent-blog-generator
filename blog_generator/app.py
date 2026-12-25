import os
from uuid import uuid4

import streamlit as st
from dotenv import load_dotenv
from langgraph.types import Command

from graph import MAX_REVISION, build_blog_graph

load_dotenv()
st.set_page_config(page_title="Blog Generator", page_icon="✍️")
st.title("Blog Generator")

try:
    api_key = st.secrets["GOOGLE_API_KEY"]
except (KeyError, FileNotFoundError):
    api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    st.info("Please configure GOOGLE_API_KEY in your environment or Streamlit Secrets.")
    st.stop()
os.environ["GOOGLE_API_KEY"] = api_key

if "blog_graph" not in st.session_state:
    st.session_state.blog_graph = build_blog_graph()
    st.session_state.config = None
    st.session_state.review_round = 0

graph = st.session_state.blog_graph
config = st.session_state.config


def run_graph(graph_input, thread_config, message):
    try:
        with st.spinner(message):
            graph.invoke(graph_input, config=thread_config)
    except Exception as error:
        st.error(f"Generation stopped ({type(error).__name__}). Check your Gemini "
                 "key, quota, and network connection, then try again.")
        if graph.get_state(thread_config).values:
            st.session_state.config = thread_config
        return

    st.session_state.config = thread_config
    st.session_state.review_round += 1
    st.rerun()


if config is None:
    with st.form("new_blog"):
        topic = st.text_input("Blog topic", placeholder="What is MCP?")
        audience = st.text_input("Target audience", value="general readers")
        submitted = st.form_submit_button("Generate research", type="primary")

    if submitted:
        if not topic.strip():
            st.error("Enter a blog topic.")
        else:
            thread_config = {"configurable": {"thread_id": uuid4().hex}}
            run_graph(
                {"topic": topic.strip(), "audience": audience.strip() or "general readers"},
                thread_config,
                "Generating research outline…",
            )
    st.stop()

if st.sidebar.button("Start a new blog"):
    st.session_state.blog_graph = build_blog_graph()
    st.session_state.config = None
    st.session_state.review_round = 0
    st.rerun()

snapshot = graph.get_state(config)
values = snapshot.values
if snapshot.next:
    st.subheader(values["topic"])

if not snapshot.next and values.get("final_blog"):
    st.subheader("Final blog")
    st.markdown(values["final_blog"])
    st.download_button(
        "Download Markdown", values["final_blog"],
        file_name="blog.md", mime="text/markdown",
    )
    st.stop()

if snapshot.next not in {("review_research",), ("review_draft",)}:
    st.warning("Generation stopped before reaching the next review.")
    if st.button("Retry generation", type="primary"):
        run_graph(None, config, "Retrying generation…")
    st.stop()

research_stage = snapshot.next == ("review_research",)
if research_stage:
    st.subheader("Review research")
    st.markdown(values["research"] or "Gemini returned an empty outline.")
    approve_label = "Approve and write draft"
else:
    st.subheader("Review draft")
    st.markdown(values["draft"] or "Gemini returned an empty draft.")
    st.caption(f"Draft revisions used: {values['revision_count']} of {MAX_REVISION}")
    approve_label = "Approve and polish blog"

can_revise = research_stage or values["revision_count"] < MAX_REVISION

with st.form(f"review_{st.session_state.review_round}"):
    if can_revise:
        feedback = st.text_area("What should change?")
    approve = st.form_submit_button(approve_label, type="primary")
    revise = can_revise and st.form_submit_button("Request revision")

if approve:
    run_graph(Command(resume="approve"), config, "Generating the next version…")
elif revise:
    if not feedback.strip():
        st.error("Enter feedback before requesting a revision.")
    else:
        run_graph(
            Command(resume={"action": "revise", "feedback": feedback.strip()}),
            config,
            "Applying your feedback…",
        )
