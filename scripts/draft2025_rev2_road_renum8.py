# -*- coding: utf-8 -*-
"""개정안 2판 제151조(정의)와 제161조(도로 현황측량) 사유에 남은 옛 조 번호를 고친다.

bd23f22 에서 2판 제126조 이후가 8씩 밀렸으나 두 조 사유의 2판 조 인용 4곳은 그대로였음.
현행 번호(제99조, 제128조, 제168조 등)와 다른 법령 조 번호는 건드리지 아니함. 2026-12-10.

  python scripts/draft2025_rev2_road_renum8.py           바뀔 곳만 보이기
  python scripts/draft2025_rev2_road_renum8.py --write   적용
"""
import io, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "draft2025.json")
FIX = {
    "def-5-2": [("제3장(제162조)에서 함께 쓰므로 제137조(정의)에 둠", "제3장(제170조)에서 함께 쓰므로 제145조(정의)에 둠")],
    "a-road-survey": [("노선측량 장 정의 조(제143조) 제7호", "노선측량 장 정의 조(제151조) 제7호"),
                      ("제218조 표기와의 충돌을 피함", "제226조 표기와의 충돌을 피함")],
}
D = json.load(io.open(P, encoding="utf-8"))
def walk(n):
    yield n
    for c in n.get("children") or []: yield from walk(c)
N = {x["id"]: x for t in D["next"][0]["tree"] for x in walk(t)}
assert N["def-5-2"]["no"] == 151 and N["a-road-survey"]["no"] == 161
done = 0
for i, pairs in FIX.items():
    for old, new in pairs:
        r = N[i]["reason"]
        if new in r and old not in r: print("이미 적용:", i, new); continue
        assert r.count(old) == 1, (i, old)
        N[i]["reason"] = r.replace(old, new); done += 1; print(i, ":", old, "=>", new)
if "--write" in sys.argv and done:
    io.open(P, "w", encoding="utf-8", newline="").write(json.dumps(D, ensure_ascii=False)); print("적용", done)
