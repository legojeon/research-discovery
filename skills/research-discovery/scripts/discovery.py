"""Prepare independent research folders and summarize evidence without altering it."""
import argparse
from datetime import date
import json
from pathlib import Path
import tempfile

if __package__:
    from . import evidence
else:
    import evidence


SEARCH = {"pending": "검색 전", "found": "자료 확인", "partial": "일부만 조회",
          "failed": "조회 실패", "no_hits": "검색 결과 없음"}
GAPS = {"missing closest papers": "비교 논문 미기록",
        "missing or changed full-text support": "원문 근거 누락 또는 변경",
        "unverified or duplicate citation": "인용 미확인 또는 중복",
        "unverified legacy citation": "인용 정보 부족",
        "no decisive comparison": "핵심 비교 근거 없음"}


def start(work, count):
    if count < 1:
        raise ValueError("count must be positive")
    work = work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix=f"discovery-{date.today()}-", dir=work))
    (root / "survey").mkdir()
    rows = []
    for n in range(1, count + 1):
        cid = f"c{n:02}"
        (root / cid / "scoop").mkdir(parents=True)
        rows.append(dict(id=cid, title="", question="", mechanism="", spark="", scoop="",
                         search=dict(status="pending", log="", limitations=""),
                         papers=[], overlap="", delta="", venue_context=""))
    data = dict(schema=3, candidates=rows)
    (root / "evidence.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return root


def cell(value):
    if not isinstance(value, str):
        raise ValueError("expected a text field")
    return " ".join(value.split()).replace("|", "\\|") or "미기록"


def report(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != 3 or not isinstance(data.get("candidates"), list) or not data["candidates"]:
        raise ValueError("use evidence.json from a new investigation")
    lines = ["# 연구 아이디어 비교", "",
             "| 후보 | 연구 질문 | 방법 | 기존 연구와 겹치는 점 | 남은 차이 | 학회 맥락 |",
             "| --- | --- | --- | --- | --- | --- |"]
    details = []
    for row in data["candidates"]:
        title = cell(row["title"] or row["id"])
        fields = [cell(row[k]) for k in ("question", "mechanism", "overlap", "delta", "venue_context")]
        lines.append("| " + " | ".join([title, *fields]) + " |")
        search = row["search"]
        status = search["status"]
        if status not in SEARCH or not isinstance(row["papers"], list):
            raise ValueError("invalid search status or papers list")
        gaps = [GAPS[g] for g in evidence.issues(row["papers"], path.parent)]
        details.extend(["", f"## {cell(row['id'])} · {title}", "",
                        f"- 검색 결과 — {SEARCH[status]}",
                        f"- 검색 기록 — {cell(search['log'])}",
                        f"- Idea Spark — {cell(row['spark'])}",
                        f"- Scoop Check — {cell(row['scoop'])}"])
        if search["limitations"]:
            details.append("- 검색 한계 — " + cell(search["limitations"]))
        if gaps:
            details.append("- 근거 확인 필요 — " + ", ".join(gaps))
        if gaps or status != "found" or not row["scoop"].strip() or not row["spark"].strip():
            details.append("- 신규성 확인에 필요한 자료가 부족합니다.")
        for paper in row["papers"]:
            if isinstance(paper, dict):
                parts = [cell(paper.get(k, "")) for k in ("title", "id", "access", "locator", "claim")]
                details.append("- 비교 자료 — " + " · ".join(parts))
    return "\n".join(lines + details)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    create = commands.add_parser("start")
    create.add_argument("--work", type=Path, required=True)
    create.add_argument("--count", type=int, default=5)
    commands.add_parser("report").add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "start":
            print(start(args.work, args.count))
        else:
            print(report(args.record.resolve()))
    except (OSError, AttributeError, KeyError, TypeError, ValueError) as err:
        parser.error(str(err))
