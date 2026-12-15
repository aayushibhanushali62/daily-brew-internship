import glob
import json
import time

from llm import call_llm


def load_kb():
    text = ""
    for path in sorted(glob.glob("kb/*.txt")):
        with open(path, encoding="utf-8") as handle:
            text += handle.read().strip() + "\n"
    return text


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew
coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""


def answer(question):
    start = time.perf_counter()
    kb = load_kb()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.perf_counter() - start, 6),
    }


if __name__ == "__main__":
    with open("eval/questions.txt", encoding="utf-8") as handle:
        questions = [q.strip() for q in handle if q.strip()]
    results = [answer(q) for q in questions]
    with open("results_baseline.json", "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
