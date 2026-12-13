# -*- coding: utf-8 -*-
r"""별표 58 비고 3과 제131조 사유가 제90조의 값과 항을 옮겨 적지 않게 고친다.

  제90조(지형도의 정확도)가 연구진 최종안(2026. 12. 13., 한 항, 절대정확도와 최대오차 표)
  으로 바뀔 예정이므로, 현행 값(1/500 수평위치 0.25미터 등)과 「제90조제2항」을 옮겨 적은
  곳을 「제90조에 따른다」 꼴로 고친다. 지금 제90조에도 그대로 맞는 문구임.
    - 별표 58 본문 비고 3, 서식 표 data/objects/draft2025/annex/별표58.xml 의 같은 줄
    - 별표 58 사유의 근거 「버전 2 제90조제1항 표와 제2항」
    - 제131조 사유의 근거 목록, 개정 사유 두 곳

  python scripts\draft2025_rev2_dlsm_cite90.py            보기만
  python scripts\draft2025_rev2_dlsm_cite90.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
XML = os.path.join(ROOT, "data", "objects", "draft2025", "annex", "별표58.xml")
WRITE = "--write" in sys.argv

OLD3 = ("3. 지형도의 정확도는 제90조제1항 표의 해당 축척 값(1/500은 수평위치 0.25미터, 표고점 0.25미터, "
        "등고선 0.5미터 이내, 1/1,000은 수평위치 0.70미터, 표고점 0.33미터, 등고선 0.5미터 이내)에 따르고, "
        "판정은 같은 조 제2항에 따른다.")
NEW3 = "3. 지형도의 정확도와 그 판정은 제90조에 따른다."
FIX = [
    ("nanx-별표-dlsm", "body", OLD3, NEW3),
    ("nanx-별표-dlsm", "reason", "정확도는 버전 2 제90조제1항 표와 제2항", "정확도는 버전 2 제90조"),
    ("dlsm-accuracy", "reason", "제19조제3항, 제90조제1항 표와 제2항, 제106조제1항", "제19조제3항, 제90조, 제106조제1항"),
    ("dlsm-accuracy", "reason", "제1항은 제90조제2항과 같이 평균제곱근오차로 산정함", "제1항은 제90조와 같이 평균제곱근오차로 산정함"),
    ("dlsm-accuracy", "reason", "제90조 표의 표고점 표준편차와 수평위치 표준편차를 요구 정확도로 씀",
     "제90조 표의 표고점과 수평위치 값을 요구 정확도로 씀"),
]


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    by = {n["id"]: n for n in walk(doc["next"][0]["tree"])}
    xml = io.open(XML, encoding="utf-8").read()
    todo = 0
    for nid, f, old, new in FIX:
        s = by[nid][f]
        if new in s and old not in s:
            continue
        assert s.count(old) == 1, (nid, f, old[:30])
        by[nid][f] = s.replace(old, new)
        todo += 1
        print("%-15s %-6s %s  →  %s" % (nid, f, old[:40], new[:40]))
    if OLD3 in xml:
        xml = xml.replace(OLD3, NEW3)
        todo += 1
        print("별표58.xml      비고 3")
    if todo == 0:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if not WRITE:
        print("\n%d곳. 적용하려면 --write 를 붙이십시오." % todo)
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    io.open(XML, "w", encoding="utf-8", newline="").write(xml)
    print("\n%d곳을 고쳤습니다." % todo)


if __name__ == "__main__":
    main()
