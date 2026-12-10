# -*- coding: utf-8 -*-
"""개정안 2판 제26조, 제136조 사유에 남은 옛 번호 「제128조」를 제136조로 고친다.

커밋 bd23f22 에서 2판 제126조 이후가 8씩 밀려 이동측량시스템의 검정이 제136조가 됨.
사용:  python scripts/eq26_renum136_20261210.py [--write]   이미 고쳐졌으면 멈춘다.
"""
import io, json, sys
sys.stdout.reconfigure(encoding="utf-8")
path = "data/draft2025.json"
D = json.loads(io.open(path, encoding="utf-8").read())


def walk(ns):
    for c in ns:
        yield c
        yield from walk(c.get("children") or [])


node = {c["id"]: c for c in walk(D["next"][0]["tree"])}
a26, mms = node["n1-3-3"], node["n4-4-2"]
assert mms["no"] == 136 and mms["title"] == "이동측량시스템의 검정"
pairs = [(a26, "이 규정 제128조는 이동측량시스템의 검정만", "이 규정 제136조는 이동측량시스템의 검정만"),
         (mms, "제128조로 새로 정한다", "제136조로 새로 정한다")]
if all(o not in c["reason"] for c, o, _ in pairs):
    raise SystemExit("이미 고쳐진 자료임")
for c, o, n in pairs:
    assert c["reason"].count(o) == 1, o
    c["reason"] = c["reason"].replace(o, n)
print("고친 곳", len(pairs))
if "--write" in sys.argv:
    io.open(path, "w", encoding="utf-8", newline="").write(json.dumps(D, ensure_ascii=False))
    print("씀:", path)
