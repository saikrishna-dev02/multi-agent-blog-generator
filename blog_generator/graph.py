from typing import Literal

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from agent import editor_agent, get_llm, researcher_agent, writer_agent
from state import BlogState

MAX_REVISION = 3


def researcher_node(state: BlogState):
    research = researcher_agent(
        get_llm(), state.topic, state.audience,
        feedback=state.research_feedback, previous=state.research,
    )
    return {"research": research, "research_feedback": ""}


def review_feedback(decision: str | dict) -> str:
    if isinstance(decision, dict):
        action = decision.get("action")
        return "" if action == "approve" else decision.get("feedback", "").strip()

    text = decision.strip()
    return "" if text.lower() in {"approve", "approved", "ok"} else text


def human_review_research_node(state: BlogState):
    decision = interrupt({"stage": "research_review", "research": state.research})
    return {"research_feedback": review_feedback(decision)}


def writer_node(state: BlogState):
    draft = writer_agent(
        get_llm(), state.topic, state.audience, research=state.research,
        feedback=state.draft_feedback, previous=state.draft,
    )
    return {
        "draft": draft,
        "draft_feedback": "",
        "revision_count": state.revision_count + int(bool(state.draft_feedback)),
    }


def human_review_writer_node(state: BlogState):
    decision = interrupt({"stage": "writer_review", "draft": state.draft})
    return {"draft_feedback": review_feedback(decision)}


def editor_node(state: BlogState):
    return {"final_blog": editor_agent(get_llm(), state.topic, state.draft)}


def route_after_research_review(state: BlogState) -> Literal["research", "writer"]:
    return "research" if state.research_feedback else "writer"


def route_after_draft_review(state: BlogState) -> Literal["writer", "editor"]:
    if state.draft_feedback and state.revision_count < MAX_REVISION:
        return "writer"
    return "editor"


def build_blog_graph():
    builder = StateGraph(BlogState)
    builder.add_node("research", researcher_node)
    builder.add_node("review_research", human_review_research_node)
    builder.add_node("writer", writer_node)
    builder.add_node("review_draft", human_review_writer_node)
    builder.add_node("editor", editor_node)

    builder.add_edge(START, "research")
    builder.add_edge("research", "review_research")
    builder.add_conditional_edges("review_research", route_after_research_review)
    builder.add_edge("writer", "review_draft")
    builder.add_conditional_edges("review_draft", route_after_draft_review)
    builder.add_edge("editor", END)
    return builder.compile(checkpointer=InMemorySaver())
