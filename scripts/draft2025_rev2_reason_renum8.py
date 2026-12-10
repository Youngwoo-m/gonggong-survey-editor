# -*- coding: utf-8 -*-
r"""개정안 2판 사유 글에 남은 옛 조 번호(정의 조 인용)를 지금 번호로 고친다.

  드론레이저측량 조 8개 삽입(bd23f22)으로 2판 제126조 이후가 8씩 밀렸으나 사유 글은
  「제N조가 됨」 문형만 고쳤다. 정의 조를 가리키는 인용은 그 정의 조 본문에 그 용어가
  실제로 있는지로 맞는 자리를 확인하여 고친다. 몇 곳은 bd23f22 이전부터 더 옛 번호
  (2026-11 번호)로 남아 있던 것이다.

    개설 정의 제145조, 노선측량 정의 제151조, 하천 및 연안측량 정의 제162조,
    용지측량 정의 제172조, 토지구획정리측량 정의 제180조,
    노선측량의 횡단측량 제158조(제5항 수심측량)

  python scripts\draft2025_rev2_reason_renum8.py            보기만
  python scripts\draft2025_rev2_reason_renum8.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "data", "draft2025.json")
WRITE = "--write" in sys.argv

# (노드 id, 옛 글, 새 글)
FIX = [
    ("def-5-3", "제2장(제150조제5항)", "제2장(제158조제5항)"),
    ("def-5-3", "제137조(정의)에 둠", "제145조(정의)에 둠"),
    ("a129", "제154조(정의)로 옮기고", "제162조(정의)로 옮기고"),
    ("del-jo-99", "개정안 제143조 각 호", "개정안 제151조 각 호"),
    ("del-jo-99", "제143조(정의)로 옮기고", "제151조(정의)로 옮기고"),
    ("del-jo-120", "개정안 제162조 각 호", "개정안 제172조 각 호"),
    ("del-jo-127", "공정에서 「용지경계 말뚝 설치」를 뺐으므로(제163조)", "공정에서 「용지경계 말뚝 설치」를 뺐으므로(제173조)"),
    ("del-jo-127", "개정안 제162조(정의) 사유, 제163조.", "개정안 제172조(정의) 사유, 제173조."),
    ("del-jo-127", "정의는 제162조(정의)에 두지", "정의는 제172조(정의)에 두지"),
    ("del-jo-133", "개정안 제170조(정의) 사유", "개정안 제180조(정의) 사유"),
    ("del-jo-140", "개정안 제170조 각 호", "개정안 제180조 각 호"),
    ("del-jo-149", "개정안 제170조 각 호", "개정안 제180조 각 호"),
    ("del-jo-149", "제170조제10호로 옮김", "제180조제10호로 옮김"),
    ("del-jo-150", "개정안 제137조, 제170조 각 호", "개정안 제145조, 제180조 각 호"),
    ("del-jo-150", "제137조(정의), 제170조(정의)로 옮기", "제145조(정의), 제180조(정의)로 옮기"),
    ("del-jo-153", "개정안 제170조 각 호", "개정안 제180조 각 호"),
    ("del-jo-160", "개정안 제170조 각 호", "개정안 제180조 각 호"),
]
EXPECT = {145: "정의", 151: "정의", 158: "노선측량의 횡단측량", 162: "정의", 172: "정의",
          173: None, 180: "정의"}


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    tree = doc["next"][0]["tree"]
    by = {n["id"]: n for n in walk(tree)}
    no = {n["no"]: n["title"] for n in walk(tree) if n.get("level") == "조" and n.get("no")}
    for k, v in EXPECT.items():
        assert v is None or no.get(k) == v, (k, no.get(k))
    print("제173조:", no.get(173))
    done = todo = 0
    for nid, old, new in FIX:
        r = by[nid]["reason"]
        if new in r and old not in r:
            done += 1
            continue
        assert r.count(old) == 1, (nid, old, r.count(old))
        by[nid]["reason"] = r.replace(old, new)
        todo += 1
        print("%-11s %s  →  %s" % (nid, old, new))
    if todo == 0:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if not WRITE:
        print("\n적용하려면 --write 를 붙이십시오.")
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n%d곳을 고쳤습니다." % todo)


if __name__ == "__main__":
    main()
