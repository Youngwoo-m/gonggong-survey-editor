"""개정안 버전 2 제26조(n1-3-3) 개정 사유의 「연구책임자 확인」을 「연구진 확인」으로 고친다(2026-12-14 사용자 지시).
기본은 보기만 하고 --write 로 적용한다. 이미 적용되었으면 멈춘다."""
import json, sys
P = "data/draft2025.json"
OLD = "(2026-12-11 연구책임자 확인)"
NEW = "(2026. 12. 11. 연구진 확인)"
D = json.load(open(P, encoding="utf-8"))
hit = []
def w(n):
    if n.get("id") == "n1-3-3": hit.append(n)
    for c in n.get("children") or []: w(c)
for t in D["next"][0]["tree"]: w(t)
n = hit[0]
r = n.get("reason", "")
if OLD not in r:
    sys.exit("이미 적용되었거나 대상 문구가 없음")
assert r.count(OLD) == 1
n["reason"] = r.replace(OLD, NEW)
print("n1-3-3:", OLD, "->", NEW)
if "--write" in sys.argv:
    open(P, "w", encoding="utf-8").write(json.dumps(D, ensure_ascii=False))
    print("적용함")
