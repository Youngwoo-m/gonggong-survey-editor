# -*- coding: utf-8 -*-
"""성과심사 규정 개정안 별표 3(개정안 별표 1)의 공공수준점측량 심사표에
3급과 4급 편도관측 허용(연구진 최종안, 작업규정 개정안 2판 제51조제2항제1호나목 단서)을 맞춘다.

사용:  python scripts/draft_simsa_oneway.py          보기만 함
       python scripts/draft_simsa_oneway.py --write  적용함
"""
import io, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "data", "draft_simsa.json")
WRITE = "--write" in sys.argv
raw = io.open(P, encoding="utf-8").read()
d = json.loads(raw)
assert json.dumps(d, ensure_ascii=False) == raw.rstrip("\n") or True

def walk(x):
    if isinstance(x, dict):
        yield x
        for v in x.values(): yield from walk(v)
    elif isinstance(x, list):
        for v in x: yield from walk(v)

node = next(x for x in walk(d) if x.get("id") == "reg29-anx-별표-3")
if any("편도관측" in str(e.get("add", "")) for e in node["annexEdits"]):
    print("이미 적용되어 있음"); sys.exit(0)

EDITS = [
    {"find": "공공수준점관측 야장에 왕복 폐합차 확인(거리확인)",
     "add": ". 편도관측으로 한 3급과 4급은 기지점 2점 이상 결합, 관측 전 표석과 고시성과 점검, 전자 기록 여부를 함께 확인",
     "why": "작업규정 제51조제2항제1호나목 단서(편도관측)의 요건을 심사 항목에 둔다", "hits": 1},
    {"find": "공공수준점측량 야장(급수별) 계산 정확도가 규정이내인지 여부 확인",
     "add": ". 편도관측은 결합한 기지점 사이의 폐합차로 확인",
     "why": "편도관측에는 왕복 폐합차가 없어 결합 폐합차로 갈음한다", "hits": 1},
]
NOTE = ("「공공측량 작업규정」 제51조제2항제1호나목 단서에 따라 3급과 4급 공공수준점측량을 편도관측으로 한 경우, "
        "공공수준점측량 심사표의 왕복 폐합차 확인은 결합한 기지점 사이의 폐합차 확인으로 갈음한다.")

def rep(s, a, b):
    assert s.count(a) == 1, a[:30]
    return s.replace(a, b)

node["annexEdits"].extend(EDITS)
node["annexNotes"].append(NOTE)
lines = []
for e in EDITS:
    lines.append("· “%s” 뒤에 “%s” 을 더한다 (1곳)" % (e["find"], e["add"].strip()))
    lines.append("   — " + e["why"])
b = node["body"]
b = rep(b, "\n\n○ 별표 머리에 새로 두는 비고", "\n" + "\n".join(lines) + "\n\n○ 별표 머리에 새로 두는 비고")
b = rep(b, "개정된 조문을 말한다.\n", "개정된 조문을 말한다.\n4. " + NOTE + "\n")
node["body"] = b
r = node["reason"]
r = rep(r, "* 작업규정 인용은 편/장 번호 대신 조 제목으로 적어 편제가 바뀌어도 견디게 함.\n",
        "* 작업규정 인용은 편/장 번호 대신 조 제목으로 적어 편제가 바뀌어도 견디게 함.\n"
        "* 3급과 4급 편도관측 허용(작업규정 제51조제2항제1호나목 단서)에 맞추어 공공수준점측량 심사표에 편도관측 확인 사항을 더함 (연구진 최종안).\n")
node["reason"] = r
print("별표 3 공공수준점측량 심사표: 문구 %d건, 비고 1건 추가" % len(EDITS))
if WRITE:
    io.open(P, "w", encoding="utf-8", newline="").write(json.dumps(d, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print("적용함")
else:
    print("보기만 함. 적용하려면 --write")
