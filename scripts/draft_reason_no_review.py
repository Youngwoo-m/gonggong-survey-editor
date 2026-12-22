# -*- coding: utf-8 -*-
"""개정안 버전 2 개정 사유에서 아직 하지 아니한 「연구진 검토」 표시를 뺀다(2026-12-22 사용자 확인).

드론레이저측량 장과 그 조, 별표의 사유 12곳, 동등성 인정 조의 사유 1곳이며 조문은 고치지 아니한다.

사용:
  python scripts/draft_reason_no_review.py           보기만
  python scripts/draft_reason_no_review.py --write   적용
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "draft2025.json")
PAIRS = [
    ("조문 초안(연구진 검토, 2026. 12. 9. 정비 사항 반영)", "조문 초안(2026. 12. 9. 정비 사항 반영)", 12),
    ("(2026-12-09 모의 검토 반영)", "(2026-12-09 보완)", 1),
]

raw = io.open(PATH, encoding="utf-8").read()
if not any(o in raw for o, _, _ in PAIRS):
    sys.exit("이미 적용되어 있음")
doc = json.loads(raw)
assert json.dumps(doc, ensure_ascii=False) == raw, "파일 서식이 되쓰기와 맞지 아니함"
want = raw
for o, n, c in PAIRS:
    assert raw.count(o) == c, "곳 수가 맞지 아니함: %s %d" % (o, raw.count(o))
    want = want.replace(o, n)


def walk(ns):
    for x in ns:
        r = x.get("reason")
        if isinstance(r, str):
            for o, n, _ in PAIRS:
                if o in r:
                    print("   %s %s" % (x.get("id"), x.get("title")))
                    r = r.replace(o, n)
            x["reason"] = r
        walk(x.get("children") or [])


walk(doc["next"][0]["tree"])
out = json.dumps(doc, ensure_ascii=False)
assert out == want, "사유 밖의 값이 달라짐"
if "--write" in sys.argv:
    io.open(PATH, "w", encoding="utf-8", newline="\n").write(out)
    print("고쳐 적음")
else:
    print("보기만 함. 적용하려면 --write")
