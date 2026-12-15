"""Оценки Lighthouse из отчётов в папке — таблицей в формате Markdown (CI показывает её на странице прогона).

    python scripts/lighthouse_summary.py pages/lighthouse

Скрипт завершается с ошибкой, если оценка доступности ниже порога: её определяет код страницы, а не скорость
машины, на которой шёл замер. Остальные оценки только показываются.
"""

import json
import sys
from pathlib import Path

CATEGORIES = ["performance", "accessibility", "best-practices", "seo"]
MIN_ACCESSIBILITY = 95


def main(folder):
    rows, failed = [], []
    for report in sorted(Path(folder).glob("*.report.json")):
        data = json.loads(report.read_text(encoding="utf-8"))
        scores = {name: round((data["categories"][name]["score"] or 0) * 100) for name in CATEGORIES}
        name = report.name.removesuffix(".report.json")
        rows.append(f"| {name} | " + " | ".join(str(scores[c]) for c in CATEGORIES) + " |")
        if scores["accessibility"] < MIN_ACCESSIBILITY:
            weak = [a["title"] for a in data["audits"].values() if a.get("score") == 0 and a["id"] in _ids(data)]
            failed.append(f"{name}: accessibility {scores['accessibility']} < {MIN_ACCESSIBILITY} — " + "; ".join(weak))
    print("### Lighthouse (phone)\n")
    print("| Page | Performance | Accessibility | Best practices | SEO |")
    print("|---|---|---|---|---|")
    print("\n".join(rows))
    print("\nMeasured on the CI runner against the development server: performance is indicative only.")
    for line in failed:
        print(f"\n**{line}**")
    return 1 if failed or not rows else 0


def _ids(data):
    """Проверки, из которых складывается оценка доступности."""
    return {ref["id"] for ref in data["categories"]["accessibility"]["auditRefs"]}


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "pages/lighthouse"))
