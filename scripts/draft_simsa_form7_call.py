# -*- coding: utf-8 -*-
"""성과심사 규정 개정안(data/draft_simsa.json)의 별지 제7호서식(심사필증)을 부르는 조문을 둔다.
verifydraft 의 「안불리는별표」 경고(별지 7)에 따른 것이다. 2026-12-20 연구책임자 결정.
- 제35조(간행심사 기간 등, 노드 a31)에 제8항을 신설한다.
- 같은 노드의 개정 사유 「개정 내용」에 제8항 신설 이유를 적는다.
별표 8(삭제하는 표준작업방법서)은 삭제 별표라 부르는 곳이 없는 것이 맞아 고치지 아니한다.

사용:  python scripts/draft_simsa_form7_call.py          보기만 함
       python scripts/draft_simsa_form7_call.py --write  적용함
"""
import io, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "data", "draft_simsa.json")
WRITE = "--write" in sys.argv


def walk(n):
    yield n
    for c in n.get("children") or []:
        yield from walk(c)


def esc(s):
    return json.dumps(s, ensure_ascii=False)[1:-1]


NEW_ITEM = "⑧ 심사수탁기관의 장은 제1항에 따라 간행심사를 완료한 경우 신청인이 요청하면 별지 제7호서식의 심사필증을 발급할 수 있다."
BODY_TAIL = "종전 심사필번호와의 연관 관계를 기록ㆍ유지하여야 한다."
NEW_REASON = ("\n\n* 제8항을 신설함 —— 별지 제7호서식 심사필증의 발급 근거를 둠. 이 서식은 「공간정보의 구축 및 관리 등에 관한 법률 시행규칙」 "
              "제17조제4항과 제5항의 신설을 전제로 하므로, 시행규칙 개정과 시행일을 맞추어야 함.")
REASON_TAIL = "관리대장에 종전 번호와의 연관 관계를 남기게 함.."

raw = io.open(P, encoding="utf-8").read()
d = json.loads(raw)
node = next(n for t in d["tree"] for n in walk(t) if n["id"] == "a31")
assert str(node["no"]) == "35" and node["title"] == "간행심사 기간 등"
if "별지 제7호서식" in node["body"]:
    print("이미 적용되어 있음")
    sys.exit(0)
assert node["body"].rstrip().endswith(BODY_TAIL) and "⑧" not in node["body"]
assert node["reason"].rstrip().endswith(REASON_TAIL)
for k, tail in (("body", BODY_TAIL), ("reason", REASON_TAIL)):
    assert raw.count(esc(node[k].rstrip())) == 1, k
body_old, reason_old = node["body"].rstrip(), node["reason"].rstrip()
out = raw.replace(esc(body_old), esc(body_old + "\n" + NEW_ITEM)).replace(esc(reason_old), esc(reason_old + NEW_REASON))
d2 = json.loads(out)
n2 = next(n for t in d2["tree"] for n in walk(t) if n["id"] == "a31")
assert n2["body"].endswith(NEW_ITEM) and n2["reason"].endswith("맞추어야 함.")
print("제35조 제8항:", NEW_ITEM)
print("개정 사유 추가:", NEW_REASON.strip())
if WRITE:
    io.open(P, "w", encoding="utf-8", newline="").write(out)
    print("적용함")
else:
    print("보기만 함. 적용하려면 --write")
