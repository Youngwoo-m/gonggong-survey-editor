# -*- coding: utf-8 -*-
"""성과심사 규정 개정안의 설명 칸에 적힌 작업규정 조 수를 개정안 버전 2에 맞춘다(2026-12-22).

「7편 234조」를 「7편 247조」로 바꾼다. 인용은 이미 버전 2 번호로 맞추었다(3670c58).

사용:
  python scripts/draft_simsa_note_count.py           보기만
  python scripts/draft_simsa_note_count.py --write   적용
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
PATH = os.path.join(DATA, "draft_simsa.json")
OLD, NEW = "개편안(7편 234조)", "개편안(7편 247조)"


def count(n):
    return (n.get("level") == "조") + sum(count(c) for c in n.get("children") or [])


tree = json.load(io.open(os.path.join(DATA, "draft2025.json"), encoding="utf-8"))["next"][0]["tree"]
parts = [count(n) for n in tree if n.get("level") == "편" and 1 <= (n.get("no") or 0) <= 7]
assert (len(parts), sum(parts)) == (7, 247), "작업규정 개정안의 편과 조 수가 다름: %s" % parts

raw = io.open(PATH, encoding="utf-8").read()
if OLD not in raw:
    sys.exit("이미 적용되어 있음")
assert raw.count(OLD) == 1 and OLD in json.loads(raw)["note"], "설명 칸 한 곳이 아님"
print("   %s 를 %s 로" % (OLD, NEW))
if "--write" in sys.argv:
    io.open(PATH, "w", encoding="utf-8", newline="\n").write(raw.replace(OLD, NEW))
    print("고쳐 적음")
else:
    print("보기만 함. 적용하려면 --write")
