import os

from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI


def get_llm(model: str = "gemini-3.1-flash-lite", temperature: float = 0.5):
    return ChatGoogleGenerativeAI(
        model=model, temperature=temperature, api_key=os.getenv("GOOGLE_API_KEY")
    )


def extract_text(content: str | list[str | dict]) -> str:
    if isinstance(content, str):
        return content

    parts = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text", ""))
    return "\n".join(parts)


researcher_prompt = ChatPromptTemplate.from_messages([
    ("system", "Write a research outline with 5–7 bullet points for the target "
               "audience, useful examples, and a suggested opening hook. "
               "Use the prior outline when applying feedback. "
               "Avoid unsupported statistics. Return only the outline."),
    ("human", "Topic: {topic}\nAudience: {audience}\n"
              "Previous outline: {previous}\nFeedback: {feedback}"),
])

writer_prompt = ChatPromptTemplate.from_messages([
    ("system", "Write a 500–800 word Markdown blog post with a title, a hook, "
               "3–5 H2 sections, and a conclusion. Match the audience. "
               "Apply feedback to the previous draft when provided. "
               "Avoid unsupported statistics and omit the word count."),
    ("human", "Topic: {topic}\nAudience: {audience}\nResearch notes: {research}\n"
              "Previous draft: {previous}\nFeedback: {feedback}"),
])

editor_prompt = ChatPromptTemplate.from_messages([
    ("system", "Polish grammar, clarity, and transitions. Preserve the draft's "
               "structure, facts, and Markdown formatting. Return only the blog post."),
    ("human", "Topic: {topic}\n\nDraft:\n{draft}"),
])


def researcher_agent(llm, topic: str, audience: str, feedback: str = "",
                     previous: str = "") -> str:
    response = (researcher_prompt | llm).invoke({
        "topic": topic, "audience": audience, "feedback": feedback, "previous": previous,
    })
    return extract_text(response.content)


def writer_agent(llm, topic: str, audience: str, research: str = "",
                 feedback: str = "", previous: str = "") -> str:
    response = (writer_prompt | llm).invoke({
        "topic": topic, "audience": audience, "research": research,
        "feedback": feedback, "previous": previous,
    })
    return extract_text(response.content)


def editor_agent(llm, topic: str, draft: str = "") -> str:
    response = (editor_prompt | llm).invoke({"topic": topic, "draft": draft})
    return extract_text(response.content)
