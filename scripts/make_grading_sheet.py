# Build a hand-grading sheet from the calibration answers (dev only).
# Output: results/grading_sheet.md. Fill in each Grade line with Correct, Partly, or Wrong.

import json
from pathlib import Path

SOURCE = Path("results/judge_calibration_answers.json")
OUT = Path("results/grading_sheet.md")


def main():
    records = json.loads(SOURCE.read_text(encoding="utf-8"))
    lines = [
        "# Hand grading: judge calibration (dev only)",
        "",
        "For each item, read the answer and the cited passages, then write one of:",
        "- **Correct**: the answer is right and the passages support it.",
        "- **Partly**: mostly right, but a claim is missing or not supported by the passages.",
        "- **Wrong**: the answer is false, or it refuses a question the docs answer.",
        "",
        "For a refusal, grade it Correct only if the docs really don't cover the question.",
        "",
    ]

    for i, r in enumerate(records, start=1):
        lines += [f"## {i}. {r['id']} ({r['group']})", "", f"**Question:** {r['question']}", ""]
        if r["refused"]:
            lines += [f"**Answer:** refused (source: {r['refusal_source']})", ""]
        else:
            lines += ["**Answer:**", "", r["answer"], ""]
        lines += ["**Passages:**", ""]
        for p in r.get("passages", []):
            lines += [f"- {p['section']}", "", "  > " + p["text"][:600].replace("\n", "\n  > "), ""]
        lines += ["**Grade:** ____________ **Reason:** ____________________________", "", "---", ""]

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {len(records)} items to {OUT}")


if __name__ == "__main__":
    main()
