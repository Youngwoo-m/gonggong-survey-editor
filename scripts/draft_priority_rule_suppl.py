# -*- coding: utf-8 -*-
"""작업규정 우선 적용(제3조, 심사 규정 제17조)의 경과조치를 두 개정안에 맞춘다(2026-12-22).

draft_priority_rule.py 를 적용한 뒤에 쓴다.
- 성과심사 규정 개정안 부칙 제3조 신설: 시행 전에 작업계획서를 낸 공공측량의 심사 기준은 종전의 제13조에 따름
- 작업규정 개정안 부칙: 본문의 단서가 제3조에도 적용되므로 본문은 두고 개정 사유만 보탬

사용:
  python scripts/draft_priority_rule_suppl.py           보기만
  python scripts/draft_priority_rule_suppl.py --write   적용
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

S3 = ("제3조(성과심사 기준에 관한 경과조치) 이 고시 시행 전에 공공측량작업계획서를 제출한 공공측량의 성과심사 기준은 "
      "제17조의 개정규정에도 불구하고 종전의 제13조에 따른다.")
NOTE = (" 제3조는 작업규정을 우선 적용하도록 바꾼 제17조의 경과조치이며, 「공공측량 작업규정」 개정안 부칙의 단서와 기준 시점(작업계획서의 제출)을 맞춘 것임. "
        "제17조제2항이 같은 규정 제3조제2항을 인용하므로 두 고시의 시행일을 같게 하여야 함.")
W17 = [
    ("○ 개정 사유:\n\n", "○ 개정 사유:\n\n* 부칙 제2조는 시행 전에 신청된 심사만 다루므로, 작업계획서를 시행 전에 내고 시행 뒤에 심사를 신청하는 측량의 기준을 부칙에서 따로 정함.\n"),
    ("○ 개정 내용:\n\n", "○ 개정 내용:\n\n* 부칙 제3조를 신설하여 시행 전에 작업계획서를 제출한 공공측량의 성과심사 기준은 종전의 제13조에 따르게 함 (2026. 12. 22.).\n"),
]
WS = [
    ("혼선을 막음.\n\n", "혼선을 막음.\n* 작업계획서보다 이 규정을 우선 적용하는 제3조제2항과 제3항도 시행 전에 작업계획서를 제출한 공공측량에는 적용하지 아니하여, 이미 낸 작업계획서에 따라 하는 작업을 보호함.\n\n"),
    ("(연구진 최종안, 2026. 12.).\n", "(연구진 최종안, 2026. 12.).\n* 이 단서는 제3조제2항과 제3항에도 적용되므로 본문은 고치지 아니함. 「측량성과 심사수탁기관의 심사업무 및 지정절차 등에 관한 규정」 개정안은 부칙 제3조에 같은 기준 시점의 경과조치를 둠 (2026. 12. 22.).\n"),
]


def load(name):
    p = os.path.join(DATA, name)
    raw = io.open(p, encoding="utf-8", newline="").read()
    doc = json.loads(raw)
    assert json.dumps(doc, ensure_ascii=False) == raw, name + " 서식이 되쓰기와 맞지 아니함"
    return p, doc


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def one(tree, nid):
    r = [n for n in walk(tree) if n.get("id") == nid]
    assert len(r) == 1, nid
    return r[0]


def sub(t, a, b):
    assert t.count(a) == 1, (t.count(a), a)
    return t.replace(a, b)


p1, d1 = load("draft2025.json")
p2, d2 = load("draft_simsa.json")
g, s = one(d1["next"][0]["tree"], "suppl-1"), one(d2["tree"], "a17")
if S3 in d2["supplement"]:
    sys.exit("이미 적용되어 있음")
assert len(d2["supplement"]) == 2 and d2["supplement"][1].startswith("제2조(경과조치)")
assert "시행 전에 작업계획서를 제출한 공공측량은 종전의 규정에 따른다" in g["body"]
assert "「공공측량 작업규정」을 우선 적용한다" in s["body"], "draft_priority_rule.py 를 먼저 적용할 것"

d2["supplement"].append(S3)
d2["supplementNote"] += NOTE
for x, y in W17:
    s["reason"] = sub(s["reason"], x, y)
for x, y in WS:
    g["reason"] = sub(g["reason"], x, y)
for t in [S3, NOTE] + [y for _x, y in W17 + WS]:
    assert not set(t) & set("·ㆍ→"), t
print("\n".join(d2["supplement"]), "\n\n" + g["body"], "\n\n" + g["reason"])
if "--write" in sys.argv:
    for p, d in ((p1, d1), (p2, d2)):
        io.open(p, "w", encoding="utf-8", newline="").write(json.dumps(d, ensure_ascii=False))
    print("적용함")
else:
    print("보기만 함. 적용하려면 --write")
