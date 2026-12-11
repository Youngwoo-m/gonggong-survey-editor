# -*- coding: utf-8 -*-
r"""개정안 2판 제132조(점군분류)의 「공공측량수행자」를 제7조의 약칭 「수행자」로 고친다.

  계기 : 2026. 12. 11. 사용자 지시. 2026. 12. 10. 들어온 드론레이저측량 조(제126조부터
         제133조까지) 가운데 제132조제7항에만 「공공측량수행자」가 남아 있어, 2026. 12. 9.
         용어수정(안) 2번(scripts\draft2025_rev2_terms.py)과 같은 기준으로 맞춘다.
  자료 : data\draft2025.json 의 next[0](2판)만 고친다. 노드는 id(dlsm-class)로 찾는다.

  실행
  python scripts\draft2025_rev2_terms_dlsm.py            보기만 한다
  python scripts\draft2025_rev2_terms_dlsm.py --write    자료에 적는다 (이미 적용되었으면 멈춤)
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draft2025_rev2_terms import find, add_to_content  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "draft2025.json")
NID, NO = "dlsm-class", 132
OLD = "⑦ 공공측량수행자는 다음 각 호의 사항을 처리이력에 적고"
NEW = "⑦ 수행자는 다음 각 호의 사항을 처리이력에 적고"
LINE = "* 제7항의 「공공측량수행자」를 제7조제1항의 약칭 「수행자」로 고침 (2026-12-11)."


def main():
    write = "--write" in sys.argv
    doc = json.load(io.open(PATH, encoding="utf-8"))
    n = find(doc["next"][0]["tree"], NID)
    assert n and n.get("no") == NO, "제%d조 노드(%s)를 찾지 못함" % (NO, NID)
    if NEW in n["body"]:
        print("멈춤: 이미 적용되었음")
        return
    assert n["body"].count(OLD) == 1, "제%d조 본문: %s" % (NO, n["body"].count(OLD))
    n["body"] = n["body"].replace(OLD, NEW)
    assert "공공측량수행자" not in n["body"]
    n["reason"] = add_to_content(n["reason"], LINE)
    print("제%d조 %s [%s] 본문 1곳, 개정 내용 1줄" % (NO, n["title"], n.get("status")))
    if write:
        io.open(PATH, "w", encoding="utf-8", newline="\n").write(json.dumps(doc, ensure_ascii=False))
        print("적었음:", PATH)
    else:
        print("(보기만 함. --write 로 적용)")


if __name__ == "__main__":
    main()
