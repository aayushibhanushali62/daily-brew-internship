import glob
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
REQUIRED_FILES = [
    "kb-001.txt",
    "kb-002.txt",
    "kb-003.txt",
    "kb-004.txt",
    "kb-005.txt",
]


def load_questions():
    questions_path = ROOT / "eval" / "questions.txt"
    lines = [
        line.strip()
        for line in questions_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return lines


def parse_kb_entry(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    values = {}
    for line in lines:
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip()
    return values


def validate():
    questions = load_questions()
    kb_paths = sorted(glob.glob(str(ROOT / "kb" / "*.txt")))
    errors = []

    if len(questions) != 15:
        errors.append("Expected 15 questions, found {}".format(len(questions)))

    if len(kb_paths) < 15:
        errors.append("Expected at least 15 KB entries, found {}".format(len(kb_paths)))

    for filename in REQUIRED_FILES:
        if not (ROOT / "kb" / filename).exists():
            errors.append("Missing required KB entry: {}".format(filename))

    for path in kb_paths:
        entry = parse_kb_entry(path)
        for key in ("id", "topic", "text"):
            if not entry.get(key):
                errors.append("{} is missing {}".format(Path(path).name, key))

    return questions, kb_paths, errors


if __name__ == "__main__":
    questions, kb_paths, errors = validate()
    if errors:
        print("Foundation validation FAILED")
        for error in errors:
            print("- " + error)
        raise SystemExit(1)
    print("Foundation validation passed")
    print("- Questions: {}".format(len(questions)))
    print("- KB entries: {}".format(len(kb_paths)))
