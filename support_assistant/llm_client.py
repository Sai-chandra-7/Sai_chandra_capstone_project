"""
llm_client.py

Thin wrapper around a real LLM call, used only when MOCK_LLM=0 (the optional,
ungraded extension). Uses Groq's free API tier via their OpenAI-compatible
client. The graded baseline (MOCK_LLM left at its default) never imports or
calls anything in this file.

Requires a GROQ_API_KEY environment variable when MOCK_LLM=0 is set - never
hardcode a key here or commit one to the repo.
"""

import os


def call_llm(prompt: str) -> str:
    """Sends a single prompt to Groq and returns the raw text response.
    Only reached when MOCK_LLM=0. Imports groq's client lazily so the mock
    (graded) path never needs the `groq` package installed at all."""
    from groq import Groq

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "MOCK_LLM=0 was set but GROQ_API_KEY is not in the environment. "
            "Get a free key at console.groq.com and export it before running."
        )

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return response.choices[0].message.content


def call_llm_for_classification(query: str) -> str:
    """Optional real-LLM classifier for classify_intent. Returns either
    'policy_question' or 'general_question'."""
    classification_prompt = f"""Classify the following customer message as exactly one label:
"policy_question" - if it's asking about Zepto's delivery, returns, membership,
tracking, cancellation, damaged items, gift cards, or support hours policies.
"general_question" - for anything else (greetings, small talk, unrelated topics).

Respond with only the label, nothing else.

Message: "{query}"
Label:"""
    raw = call_llm(classification_prompt).strip().lower()
    return "policy_question" if "policy_question" in raw else "general_question"
