from machines.clients import openai_client
from machines.config import get_settings

SYSTEM_PROMPT = "You are a CV review agent."


def get_search_term(cv_text: str) -> str:
    # Fresh conversation per call so one user's CV never ends up in another's request
    messages: list = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": "Based on this CV, return ONLY a search term that can be used in Arbetsförmedlingens API as a query."
            "CV\n-----\n" + cv_text,
        },
    ]

    content = (
        openai_client()
        .chat.completions.create(
            model=get_settings().chat_deployment,
            messages=messages,
        )
        .choices[0]
        .message.content
    )
    search_term = (content or "").strip().strip("\"'")
    if not search_term:
        raise RuntimeError("The LLM returned no search term for this CV")
    return search_term
