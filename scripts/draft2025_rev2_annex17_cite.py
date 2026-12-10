# -*- coding: utf-8 -*-
r"""개정안 2판 별표 17(nanx-별표-2) 사유에 남은 옛 조 번호 2곳을 지금 번호로 고친다.

  계기 : 2026. 12. 10. 전자납품규격 세션 요청. bd23f22(드론레이저측량 조 신설)로
         옛 제126조 이후가 8조씩 밀렸는데 별표 17 사유의 인용 두 곳이 옛 번호로 남음.
  확인 : 제150조는 「준공 후 측량」이고 제7항이 「성과 등의 종류는 별표 17에서 정한다」임.
         제161조는 「도로 현황측량」이고 제12항이 성과 목록의 각 호를 둠.
         옛 번호 제142조는 지금 「3차원공간정보 구축」, 제153조는 「노선측량의 작업수행계획」임.

  실행
  python scripts\draft2025_rev2_annex17_cite.py          보기만 한다
  python scripts\draft2025_rev2_annex17_cite.py --write  자료에 적는다 (이미 적용되었으면 멈춤)
"""
import io
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "draft2025.json")
NID = "nanx-별표-2"

# (옛 글, 새 글, 인용하는 조 번호, 그 조의 제목, 항 머리글)
EDITS = [
    ("—— 제142조제7항이 성과 등의 종류를 이 별표에 맡김.",
     "—— 제150조제7항이 성과 등의 종류를 이 별표에 맡김.", 150, "준공 후 측량", "⑦"),
    ("도로 현황측량에 고유한 성과는 제153조제12항 각 호를 인용하여",
     "도로 현황측량에 고유한 성과는 제161조제12항 각 호를 인용하여", 161, "도로 현황측량", "⑫"),
]


def nodes_of(tree):
    out = []

    def walk(n):
        if isinstance(n, list):
            for x in n:
                walk(x)
            return
        out.append(n)
        for c in n.get("children") or []:
            walk(c)
    walk(tree)
    return out


def main():
    write = "--write" in sys.argv
    raw = io.open(PATH, encoding="utf-8").read()
    doc = json.loads(raw)
    assert json.dumps(doc, ensure_ascii=False) == raw
    ns = nodes_of(doc["next"][0]["tree"])
    arts = {n["no"]: n for n in ns if not n.get("annexRef") and isinstance(n.get("no"), int)}
    node = next(n for n in ns if n.get("id") == NID)
    assert node["annexRef"]["gubun"] == "별표" and str(node["annexRef"]["no"]) == "17"
    reason = node["reason"]
    if all(new in reason and old not in reason for old, new, *_ in EDITS):
        print("멈춤: 이미 적용되었음")
        return
    for old, new, no, title, para in EDITS:
        a = arts[no]
        assert a["title"] == title, (no, a["title"])
        assert ("\n" + para) in "\n" + a["body"], (no, para)
        assert reason.count(old) == 1, old
        reason = reason.replace(old, new)
        print("별표 17 사유: %s  =>  %s" % (old, new))
    node["reason"] = reason
    if write:
        st = subprocess.run(["git", "status", "--porcelain", "data/draft2025.json"],
                            cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if st:
            print("멈춤: data/draft2025.json 에 커밋 전 변경이 있음 —", st)
            sys.exit(1)
        io.open(PATH, "w", encoding="utf-8", newline="\n").write(json.dumps(doc, ensure_ascii=False))
        print("적었음:", PATH)
    else:
        print("(보기만 함. --write 로 적용)")


if __name__ == "__main__":
    main()
