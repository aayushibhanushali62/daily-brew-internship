import json
import os
import statistics

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

if load_dotenv:
    load_dotenv()


def load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def summarize(rows):
    return {
        "count": len(rows),
        "avg_input_tokens": round(statistics.mean(row["input_tokens"] for row in rows), 1),
        "avg_output_tokens": round(statistics.mean(row["output_tokens"] for row in rows), 1),
        "avg_latency_s": round(statistics.mean(row["latency_s"] for row in rows), 3),
    }


def estimate_cost_rupees(rows):
    input_price_value = os.getenv("LLM_INPUT_PRICE_USD_PER_MILLION", "").strip()
    output_price_value = os.getenv("LLM_OUTPUT_PRICE_USD_PER_MILLION", "").strip()
    usd_to_inr_value = os.getenv("USD_TO_INR", "").strip()
    if not rows or not input_price_value or not output_price_value or not usd_to_inr_value:
        return None
    input_price = float(input_price_value)
    output_price = float(output_price_value)
    usd_to_inr = float(usd_to_inr_value)
    avg_input = statistics.mean(row["input_tokens"] for row in rows)
    avg_output = statistics.mean(row["output_tokens"] for row in rows)
    usd_per_question = (
        avg_input * input_price + avg_output * output_price
    ) / 1_000_000
    return round(usd_per_question * usd_to_inr * 1000, 4)


if __name__ == "__main__":
    try:
        baseline = summarize(load("results_baseline.json"))
    except FileNotFoundError:
        baseline = {"error": "run python baseline.py first"}
    try:
        mine = summarize(load("results_mine.json"))
    except FileNotFoundError:
        mine = {"error": "run python mine.py first"}

    try:
        baseline_rows = load("results_baseline.json")
    except FileNotFoundError:
        baseline_rows = []
    try:
        mine_rows = load("results_mine.json")
    except FileNotFoundError:
        mine_rows = []

    output = {
        "baseline": baseline,
        "mine": mine,
        "estimated_cost_rupees_per_1000": {
            "baseline": estimate_cost_rupees(baseline_rows),
            "mine": estimate_cost_rupees(mine_rows),
        },
    }
    print(json.dumps(output, indent=2))
