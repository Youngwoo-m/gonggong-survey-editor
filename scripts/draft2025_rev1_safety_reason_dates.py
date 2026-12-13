# -*- coding: utf-8 -*-
r"""개정안 버전 1 안전관리 조문과 별표, 별지의 개정 사유에 남은 「2026-12-09」 꼴 날짜를
「2026. 12. 9.」 꼴로 고친다.
  버전 2 는 draft2025_rev2_safety_reason_dates.py 로 고침(커밋 8e32f50).

  서식 본문(별지 기재 예시의 날짜)은 고치지 아니한다.

  python scripts\draft2025_rev1_safety_reason_dates.py            보기만
  python scripts\draft2025_rev1_safety_reason_dates.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, re, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
WRITE = "--write" in sys.argv

IDS = ["def-231569", "n6-1-1", "a192", "n6-1-4", "n6-1-6", "n6-1-7", "n6-2-1", "a191", "a196",
       "a194", "a199", "n6-3-1", "n6-3-2", "a246",
       "reg01-anx-별표-32", "reg01-anx-별표-33", "reg01-anx-별표-34", "reg01-anx-별표-35",
       "nanx-별표-10", "nanx-별지-1", "nanx-별지-2", "nanx-별지-3"]
PAT = re.compile(r"(?<!\d)(20\d\d)-(\d\d)-(\d\d)(?!\d)")


def fix(m):
    return "%s. %d. %d." % (m.group(1), int(m.group(2)), int(m.group(3)))


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


doc = json.load(io.open(SRC, encoding="utf-8"))
hits = 0
for n in walk(doc["tree"]):
    if n.get("id") not in IDS or not isinstance(n.get("reason"), str):
        continue
    for m in PAT.finditer(n["reason"]):
        hits += 1
        print(n["id"], ":", n["reason"][max(0, m.start() - 20):m.end() + 6].replace("\n", " "),
              "=>", fix(m))
    n["reason"] = PAT.sub(fix, n["reason"])

if hits == 0:
    print("이미 적용되어 있습니다 —— 멈춥니다.")
    sys.exit(0)
print("고칠 곳", hits)
if WRITE:
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("적용함")
