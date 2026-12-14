# -*- coding: utf-8 -*-
r"""개정안 2판 제38조와 제51조의 개정 사유에 삭제한 제1항의 정의를 받는 조문 번호를 적는다.

  계기 : 2026. 12. 14. 사용자 지시. 삭제하는 항도 개정 사유에 삭제 이유를 적고, 내용을 이어받는
         조문이 있으면 밝히는 규칙에 따라 「용어 정의(...)를 『정의』 조문으로 이동」에 받는 조문의
         번호를 넣는다. 사유 줄은 현행 번호임을 밝혀 「현행 제1항」으로 적는다.
         - 제38조(공공삼각점측량 관측) 현행 제24조제1항: 제35조(정의) 제2호로 옮김
         - 제51조(공공수준점측량 관측) 현행 제38조제1항: 제48조(정의) 제1호로 옮김
  자료 : data\draft2025.json 의 next[0](2판)만 고친다. 받는 조문의 번호와 호는 실행할 때 본문으로 확인한다.

  실행
  python scripts\draft2025_rev2_delreason_defs.py            보기만 한다
  python scripts\draft2025_rev2_delreason_defs.py --write    자료에 적는다 (이미 적용되었으면 멈춤)
  python scripts\draft2025_rev2_delreason_defs.py --write --path <json>   다른 파일에 적는다
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "draft2025.json")

# (삭제한 항이 있는 조, 정의 이름, 받는 조, 받는 호)
ITEMS = [
    (38, "공공삼각점측량 관측", 35, 2),
    (51, "공공수준점측량 관측", 48, 1),
]


def walk(nodes):
    for n in nodes:
        yield n
        yield from walk(n.get("children") or [])


def article(tree, no):
    hits = [n for n in walk(tree) if n.get("level") == "조" and n.get("no") == no and not n.get("branch")]
    assert len(hits) == 1, "제%d조: %d개" % (no, len(hits))
    return hits[0]


def main():
    write = "--write" in sys.argv
    path = sys.argv[sys.argv.index("--path") + 1] if "--path" in sys.argv else PATH
    doc = json.load(io.open(path, encoding="utf-8"))
    tree = doc["next"][0]["tree"]
    done = 0
    for no, term, dno, ho in ITEMS:
        d = article(tree, dno)
        assert d["title"] == "정의", "제%d조 제목: %s" % (dno, d["title"])
        assert re.search(r"(^|\n)%d\. \"%s\"이란" % (ho, re.escape(term)), d["body"]), \
            "제%d조제%d호에 「%s」 정의가 없음" % (dno, ho, term)
        n = article(tree, no)
        # 처음 적용(dbd2c12)은 「제1항」으로 적었으나, 생성기가 이를 개정안 제1항 행에도 붙이므로
        # 현행 번호임을 밝혀 「현행 제1항」으로 고친다.
        olds = ["* 용어 정의(%s)를 「정의」 조문으로 이동." % term,
                "* 제1항의 용어 정의(%s)를 제%d조(정의) 제%d호로 옮기고 제1항을 삭제함." % (term, dno, ho)]
        new = "* 현행 제1항의 용어 정의(%s)를 제%d조(정의) 제%d호로 옮기고 현행 제1항을 삭제함." % (term, dno, ho)
        if new in n["reason"]:
            print("제%d조: 이미 적용되었음" % no)
            done += 1
            continue
        old = [o for o in olds if n["reason"].count(o) == 1]
        assert len(old) == 1, "제%d조 사유에서 고칠 줄을 찾지 못함" % no
        old = old[0]
        n["reason"] = n["reason"].replace(old, new)
        print("제%d조 %s: %s" % (no, n["title"], new))
    if done == len(ITEMS):
        print("멈춤: 이미 적용되었음")
        return
    if write:
        io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(doc, ensure_ascii=False))
        print("적었음:", path)
    else:
        print("(보기만 함. --write 로 적용)")


if __name__ == "__main__":
    main()
