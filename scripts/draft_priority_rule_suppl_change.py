# -*- coding: utf-8 -*-
"""시행 뒤에 작업계획서를 변경하여 제출하는 경우를 두 개정안의 부칙에 넣는다(2026-12-22).

draft_priority_rule_suppl.py 를 적용한 뒤에 쓴다.
변경한 사항은 새 규정에 따르고, 변경하지 아니한 사항은 종전의 규정에 따른다.

사용:
  python scripts/draft_priority_rule_suppl_change.py           보기만
  python scripts/draft_priority_rule_suppl_change.py --write   적용
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

OLD_W = "이 고시 시행 전에 작업계획서를 제출한 공공측량은 종전의 규정에 따른다."
ADD_W = " 이 경우 이 고시 시행 후에 작업계획서를 변경하여 제출하면 그 변경한 사항은 이 고시에 따른다."
ADD_S = " 다만, 이 고시 시행 후에 공공측량작업계획서를 변경하여 제출한 경우 그 변경한 사항의 성과심사 기준은 제17조의 개정규정에 따른다."
WHY = "* 시행 뒤에 작업계획서를 변경하면서 작업규정과 다른 사항을 새로 넣는 일을 막기 위하여, 변경한 사항은 새 규정에 따르게 함. 변경하지 아니한 사항은 종전의 규정에 따르므로 진행 중인 작업은 보호됨.\n"
WHAT_W = "* 후단을 더하여 시행 후에 작업계획서를 변경하여 제출하면 그 변경한 사항은 이 고시에 따르게 함 (2026. 12. 22.).\n"
WHAT_S = "* 부칙 제3조에 단서를 두어 시행 후에 변경하여 제출한 사항의 성과심사 기준은 이 조에 따르게 함 (2026. 12. 22.).\n"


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
if ADD_W in g["body"] or ADD_S in d2["supplement"][-1]:
    sys.exit("이미 적용되어 있음")
assert g["body"].endswith(OLD_W)
assert len(d2["supplement"]) == 3 and d2["supplement"][2].startswith("제3조(성과심사 기준에 관한 경과조치)")
g["body"] += ADD_W
d2["supplement"][2] += ADD_S
for n, what in ((g, WHAT_W), (s, WHAT_S)):
    n["reason"] = sub(n["reason"], "○ 개정 사유:\n\n", "○ 개정 사유:\n\n" + WHY)
    n["reason"] = sub(n["reason"], "○ 개정 내용:\n\n", "○ 개정 내용:\n\n" + what)
g["reason"] = sub(g["reason"], "적용되므로 본문은 고치지 아니함.", "적용됨.")
for t in (ADD_W, ADD_S, WHY, WHAT_W, WHAT_S):
    assert not set(t) & set("·ㆍ→"), t
print(g["body"], "\n\n" + d2["supplement"][2], "\n\n" + g["reason"])
if "--write" in sys.argv:
    for p, d in ((p1, d1), (p2, d2)):
        io.open(p, "w", encoding="utf-8", newline="").write(json.dumps(d, ensure_ascii=False))
    print("적용함")
else:
    print("보기만 함. 적용하려면 --write")
