"""Create topics and quiz questions on demand with the Gemini API (key in GEMINI_API_KEY)."""
import json
import os
import urllib.request

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")


def _ask(prompt):
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                         "generationConfig": {"responseMimeType": "application/json"}}).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=60) as res:
        parts = json.load(res)["candidates"][0]["content"]["parts"]
    return json.loads("".join(p.get("text", "") for p in parts if not p.get("thought")))


def make_topics(subject):
    """Return up to 3 (name, difficulty) pairs, or [] if generation fails."""
    try:
        data = _ask(f"List 3 core study topics for the subject {json.dumps(subject)}. "
                    'Return JSON: [{"name": str, "difficulty": 1, 2 or 3}]. Return [] if it is not a study subject.')
        return [(str(t["name"])[:120], t["difficulty"] if t["difficulty"] in (1, 2, 3) else 2) for t in data[:3]]
    except Exception as e:
        print("Topic generation failed:", e)
        return []


def make_questions(subject, topic):
    """Return 5 (question, options, answer index) tuples, or [] if generation fails."""
    try:
        data = _ask(f"Write 5 multiple-choice questions on topic {json.dumps(topic)} in subject {json.dumps(subject)}. "
                    "Each has 3 options and exactly one correct answer. "
                    'Return JSON: [{"q": str, "options": [str, str, str], "answer": index 0-2}].')
        out = [(str(d["q"]), [str(o) for o in d["options"]], int(d["answer"])) for d in data[:5]]
        return out if all(len(o) == 3 and 0 <= a < 3 for _, o, a in out) else []
    except Exception as e:
        print("Quiz generation failed:", e)
        return []
