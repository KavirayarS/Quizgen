# quizgen1/gemini_utils.py
import os
import json
import re
import logging
import google.generativeai as genai

logger = logging.getLogger(__name__)

# configure API key once (use environment variable)
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# Preferred model (can be set via env var GEMINI_MODEL)
# Change GEMINI_MODEL in your environment if you need a specific model.
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Additional fallback candidates to try if the preferred model fails
FALLBACK_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.5-pro",
    "gemini-flash-latest",
    # last resort Vertex model (if configured in your account)
    "text-bison-001",
]

def _candidate_models():
    """Return ordered list of model names to try (env override first)."""
    preferred = os.getenv("GEMINI_MODEL")
    candidates = []
    if preferred:
        candidates.append(preferred)
    # Add default & fallbacks without duplicates
    for m in [DEFAULT_MODEL] + FALLBACK_MODELS:
        if m and m not in candidates:
            candidates.append(m)
    return candidates

def _call_model(prompt, model_name):
    """Call a single model and return response.text (may raise)."""
    model = genai.GenerativeModel(model_name)
    resp = model.generate_content(prompt)
    return resp.text.strip()

def get_gemini_response(prompt, model_name=None):
    """
    Robust wrapper: tries model_name (if provided) else iterates candidate models.
    Returns text on success or raises a RuntimeError listing tried models.
    """
    tried = []
    last_exc = None
    models = [model_name] if model_name else _candidate_models()
    for m in models:
        if not m:
            continue
        tried.append(m)
        try:
            text = _call_model(prompt, m)
            return text
        except Exception as e:
            logger.warning("Gemini model %s failed: %s", m, e, exc_info=True)
            last_exc = e
    raise RuntimeError(f"All models failed. Tried: {tried}. Last error: {last_exc}")

# ---------- existing generate_quiz but using get_gemini_response ----------
def generate_quiz(category, subcategory, num_questions):
    prompt = f"""
    Generate exactly {num_questions} multiple-choice questions on {subcategory} under {category}.
    Return only valid JSON. No explanations, no extra text.
    JSON format:
    [
        {{
            "question": "string",
            "options": ["A", "B", "C", "D"],
            "answer": "string from options"
        }}
    ]
    """

    # Use the robust wrapper (uses GEMINI_MODEL env var or fallbacks)
    raw_text = get_gemini_response(prompt)

    # Normalize text (remove fences)
    if raw_text.startswith("```"):
        raw_text = re.sub(r"^```(json)?", "", raw_text, flags=re.IGNORECASE).strip()
        raw_text = re.sub(r"```$", "", raw_text).strip()

    try:
        questions = json.loads(raw_text)
    except Exception:
        # Fallback: extract JSON array with regex
        match = re.search(r"\[.*\]", raw_text, re.DOTALL)
        if match:
            try:
                questions = json.loads(match.group(0))
            except Exception:
                questions = []
        else:
            questions = []

    if not isinstance(questions, list):
        questions = []

    cleaned = []
    for i, q in enumerate(questions, 1):
        if isinstance(q, dict) and "question" in q and "options" in q:
            cleaned.append(q)
        elif isinstance(q, str):
            cleaned.append({
                "question": q,
                "options": ["A", "B", "C", "D"],
                "answer": "A"
            })
        else:
            cleaned.append({
                "question": f"Placeholder Q{i}?",
                "options": ["A", "B", "C", "D"],
                "answer": "A"
            })

    questions = cleaned[:num_questions]
    while len(questions) < num_questions:
        questions.append({
            "question": f"Placeholder Q{len(questions)+1}?",
            "options": ["A", "B", "C", "D"],
            "answer": "A"
        })

    return questions

# ---------- chatbot_response using get_gemini_response ----------
def chatbot_response(query, user=None, db_context=None, model_name=None):
    """
    Build a helpful prompt including DB context and ask Gemini.
    model_name optional overrides env/default.
    """
    context = (
        "You are QuizGen's assistant. The assistant may only answer queries about the user's quizzes, "
        "performance, strengths/weaknesses, and quiz trends using the provided database context. "
        "If the query is unrelated to quiz data, politely refuse and indicate you are restricted to quiz-related responses.\n\n"
    )

    if user:
        context += f"User: {user}\n"
    if db_context:
        context += f"--- START DATABASE CONTEXT ---\n{db_context}\n--- END DATABASE CONTEXT ---\n\n"

    full_prompt = context + f"User query: {query}\nAssistant:"

    # Use robust wrapper (tries model_name first, then candidates)
    reply = get_gemini_response(full_prompt, model_name=model_name)
    return reply
