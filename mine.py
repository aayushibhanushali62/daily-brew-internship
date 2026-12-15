import glob
import json
import re
import time
import math
from collections import Counter

from llm import call_llm


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew
coffee.
Answer ONLY using the retrieved knowledge below. If the answer is not in it,
say you are not sure and offer to connect the customer to the support team.
Understand common Hinglish and respond in the customer's language when practical.
Never give medical advice."""

STOPWORDS = {
    "a", "an", "and", "are", "can", "does", "for", "from", "how", "i", "in",
    "is", "it", "me", "of", "on", "please", "the", "to", "with", "what",
}
HINGLISH_ALIASES = {
    "kitne": "how",
    "din": "days",
    "chalega": "last",
    "khulne": "opened",
    "baad": "after",
    "ghar": "home",
    "banao": "make",
}


def load_entries():
    entries = []
    for path in sorted(glob.glob("kb/*.txt")):
        with open(path, encoding="utf-8") as handle:
            body = handle.read().strip()
        first_line = body.splitlines()[0].strip()
        match = re.match(r"id:\s*([^\n]+)", first_line)
        entry_id = match.group(1).strip() if match else path
        entries.append({"id": entry_id, "text": body})
    return entries


def tokens(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    normalized = [HINGLISH_ALIASES.get(word, word) for word in words]
    return [word for word in normalized if word not in STOPWORDS]


def retrieve(question, entries, limit=3):
    """Rank entries with a small BM25 implementation.

    BM25 rewards distinctive query terms while reducing the influence of
    unusually long documents. No external packages or embedding API is needed.
    """
    query_terms = tokens(question)
    if not query_terms:
        return []

    documents = [tokens(entry["text"]) for entry in entries]
    document_lengths = [len(document) for document in documents]
    average_length = (
        sum(document_lengths) / len(document_lengths)
        if document_lengths else 1
    )

    document_frequency = Counter()
    for document in documents:
        document_frequency.update(set(document))

    scored = []
    k1 = 1.5
    b = 0.75
    for entry, document, length in zip(entries, documents, document_lengths):
        frequency = Counter(document)
        score = 0.0
        for term in set(query_terms):
            term_frequency = frequency.get(term, 0)
            if term_frequency == 0:
                continue
            df = document_frequency[term]
            inverse_document_frequency = math.log(
                1 + (len(documents) - df + 0.5) / (df + 0.5)
            )
            length_normalization = (
                term_frequency * (k1 + 1)
                / (
                    term_frequency
                    + k1 * (1 - b + b * length / average_length)
                )
            )
            score += inverse_document_frequency * length_normalization
        if score:
            scored.append((score, entry))

    scored.sort(key=lambda item: (-item[0], item[1]["id"]))
    return [entry for _, entry in scored[:limit]]


def medical_safety_reply(question):
    if re.search(
        r"\b(pregnan\w*|heart|medication|medicine|medical|condition)\b",
        question.lower(),
    ):
        return (
            "Daily Brew products are food, not medicine. For pregnancy, heart "
            "conditions, or medication questions, please consult your doctor."
        )
    return None


def fixed_order_reply(question):
    normalized = question.lower()
    order_terms = (
        r"\b(order|shipment|delivery|shipped|delivered|awb|tracking|track)\b"
    )
    hinglish_terms = (
        r"(mer[a-z]* order|order (ka|kaise|kidhar|kahan)|"
        r"delivery (kab|kahan)|pahuncha|shipment)"
    )
    if re.search(order_terms, normalized) or re.search(hinglish_terms, normalized):
        if re.search(r"\b(late|angry|frustrated|hasn't arrived|not arrived)\b", normalized):
            return (
                "I'm sorry your order is delayed. Please share the order number "
                "or AWB so our support team can check it."
            )
        return (
            "I can help with the status, but I need the order number (or AWB). "
            "Please share it privately here or with our support team."
        )
    return None


class AnswerCache:
    def __init__(self):
        self._data = {}

    @staticmethod
    def key(question):
        words = tokens(question)
        normalized = " ".join(words)
        return normalized

    def get(self, question):
        return self._data.get(self.key(question))

    def set(self, question, value):
        self._data[self.key(question)] = value


CACHE = AnswerCache()


def answer(question):
    start = time.perf_counter()
    safe_reply = medical_safety_reply(question)
    if safe_reply:
        return {
            "question": question,
            "answer": safe_reply,
            "input_tokens": 0,
            "output_tokens": 0,
            "latency_s": round(time.perf_counter() - start, 6),
            "mode": "safety",
        }

    fixed = fixed_order_reply(question)
    if fixed:
        return {
            "question": question,
            "answer": fixed,
            "input_tokens": 0,
            "output_tokens": 0,
            "latency_s": round(time.perf_counter() - start, 6),
            "mode": "fixed",
        }

    cached = CACHE.get(question)
    if cached:
        cached = dict(cached)
        cached["question"] = question
        cached["input_tokens"] = 0
        cached["output_tokens"] = 0
        cached["latency_s"] = round(time.perf_counter() - start, 6)
        cached["mode"] = "cache"
        return cached

    entries = load_entries()
    selected = retrieve(question, entries)
    retrieval_text = "\n\n".join(entry["text"] for entry in selected)
    system = SYSTEM_PROMPT + "\n\nKNOWLEDGE BASE:\n" + retrieval_text
    text, tok_in, tok_out = call_llm(system, question)
    result = {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.perf_counter() - start, 6),
        "mode": "retrieval",
    }
    CACHE.set(question, result)
    return result


if __name__ == "__main__":
    with open("eval/questions.txt", encoding="utf-8") as handle:
        questions = [q.strip() for q in handle if q.strip()]
    results = [answer(q) for q in questions]
    with open("results_mine.json", "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
