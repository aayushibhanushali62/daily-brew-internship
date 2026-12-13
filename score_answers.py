import json
import sys


def score_answers(results_path):
    with open(results_path, encoding="utf-8") as handle:
        rows = json.load(handle)
    if len(rows) != 15:
        raise ValueError("Expected 15 result rows in {}".format(results_path))

    scores = []
    print("Hand-score each answer against eval/expected.md.")
    for index, row in enumerate(rows, start=1):
        print("\n{}. {}".format(index, row["question"]))
        print("Answer: {}".format(row["answer"]))
        while True:
            value = input("Good answer? (y/n): ").strip().lower()
            if value in ("y", "n"):
                scores.append(value == "y")
                break
    print("\nGood answers: {}/15".format(sum(scores)))
    return sum(scores)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python score_answers.py results.json")
    score_answers(sys.argv[1])
