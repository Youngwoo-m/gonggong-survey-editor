# -*- coding: utf-8 -*-
r"""개정안 신설 별표의 서식 표(data\objects\draft2025\annex) 번호를 본문 번호에 맞추고 별표 58을 더한다.

  2026. 12. 9. 커밋 2a0c791 이 별표 51(안전관리비 계상 요율)을 지우고 별표 52~58 을
  51~57 로 당겼으나, 서식 표 자리(annex-index.json 과 XML)는 옛 번호로 남았다.
  그래서 편집기의 「서식 표」가 별표 55, 56, 57 에서 한 칸 뒤의 별표 표를 보였다.

    별표56.xml(안전교육ㆍ훈련)   → 별표55.xml
    별표57.xml(정확도 관리표)     → 별표56.xml
    별표58.xml(RTK-GNSS 교차)    → 별표57.xml
    별표51(안전관리비 계상 요율) → 색인에서 뺌 (파일은 이전버전 자리로 옮김)
    별표58.xml                     드론레이저측량의 점밀도와 정확도 기준(2판 신설)을 새로 지음

  번호는 제목으로 개정안 1판과 2판의 신설 별표를 찾아 맞춘다. 두 판의 번호가
  다르면 멈춘다(별표 58 은 2판에만 있음).

  python scripts\annexindex_2025_renum.py            보기만
  python scripts\annexindex_2025_renum.py --write    적용 (이미 맞으면 멈춤)
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "objects", "draft2025", "annex")
OLD = os.path.join(OUT, "이전버전")
INDEX = os.path.join(ROOT, "data", "objects", "draft2025", "annex-index.json")
SRC = os.path.join(ROOT, "data", "draft2025.json")
TBL = os.path.join(ROOT, "data", "objects", "reg01", "t4321.xml")
WRITE = "--write" in sys.argv
NL = "\n"

MOVES = [("별표56", "별표55"), ("별표57", "별표56"), ("별표58", "별표57")]   # 이 차례로 옮겨야 겹치지 않음
DROP = "별표51"
NEW = "별표58"
NEW_TITLE = "드론레이저측량의 점밀도와 정확도 기준"
SOURCE = "작업규정 개정안 2판 (scripts/annexindex_2025_renum.py, 드론레이저측량 조문 초안)"


def norm(s):
    return re.sub(r"[ㆍ·\s]", "", s or "")


def annexes(tree):
    out = {}
    for g in tree:
        if g.get("isAnnex"):
            for c in g.get("children") or []:
                r = c.get("annexRef") or {}
                out[norm(c.get("title"))] = "%s%s" % (r.get("gubun"), r.get("no"))
    return out


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def new_xml(node):
    body = node["body"]
    head, tail = body.split('<img id="t4321"></img>')
    x = io.open(TBL, encoding="utf-8").read()
    rows = re.search(r"(  <row>.*</row>)", x, re.S).group(1)
    nrow = len(re.findall(r"<row>", rows))
    rows = NL.join("  " + ln for ln in rows.split(NL))
    return NL.join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<annex id="별표58" gubun="별표" no="58" title="%s" source="%s">' % (esc(NEW_TITLE), esc(SOURCE)),
        "  <text>[별표 58]", "%s %s</text>" % (NEW_TITLE, esc(head.strip())),
        '  <table rows="%d" cols="6">' % nrow, rows, "  </table>",
        "  <text>%s</text>" % esc(tail.strip()), "</annex>", ""]), nrow


def main():
    ix = json.load(io.open(INDEX, encoding="utf-8"))
    if NEW in ix and norm(ix[NEW]["title"]) == norm(NEW_TITLE):
        raise SystemExit("이미 맞추어져 있습니다 —— 멈춥니다.")
    d = json.load(io.open(SRC, encoding="utf-8"))
    v1, v2 = annexes(d["tree"]), annexes(d["next"][0]["tree"])

    for old, new in MOVES:
        t = norm(ix[old]["title"])
        assert v1.get(t) == new and v2.get(t) == new, (old, ix[old]["title"], v1.get(t), v2.get(t))
    assert norm(ix[DROP]["title"]) not in v1 and norm(ix[DROP]["title"]) not in v2
    assert v2.get(norm(NEW_TITLE)) == NEW and norm(NEW_TITLE) not in v1
    # 나머지 항목은 번호가 맞는지 확인만
    for k, m in ix.items():
        if k in dict(MOVES) or k == DROP:
            continue
        t = norm(m["title"])
        assert v2.get(t) == k, ("어긋남", k, m["title"], v2.get(t))

    node = next(c for g in d["next"][0]["tree"] if g.get("isAnnex")
                for c in g["children"] if norm(c["title"]) == norm(NEW_TITLE))
    xml, nrow = new_xml(node)
    for old, new in MOVES:
        print("%s(%s) → %s" % (old, ix[old]["title"], new))
    print("%s(%s) 색인에서 뺌, 파일은 이전버전 으로" % (DROP, ix[DROP]["title"]))
    print("%s 새로 지음 (표 %d행 6열)" % (NEW, nrow))
    if not WRITE:
        print(NL + xml[:900] + NL + "\n적용하려면 --write 를 붙이십시오.")
        return

    os.makedirs(OLD, exist_ok=True)
    os.replace(os.path.join(OUT, DROP + ".xml"), os.path.join(OLD, DROP + "_안전관리비계상요율.xml"))
    meta = {}
    for old, new in MOVES:
        p = os.path.join(OUT, old + ".xml")
        x = io.open(p, encoding="utf-8").read()
        n = new[2:]
        x = x.replace('id="%s"' % old, 'id="%s"' % new, 1).replace('no="%s"' % old[2:], 'no="%s"' % n, 1)
        x = x.replace("[별표 %s]" % old[2:], "[별표 %s]" % n, 1)
        io.open(os.path.join(OUT, new + ".xml"), "w", encoding="utf-8", newline=NL).write(x)
        if old != MOVES[-1][0]:
            pass
        m = dict(ix[old])
        m["file"] = new + ".xml"
        meta[new] = m
    io.open(os.path.join(OUT, NEW + ".xml"), "w", encoding="utf-8", newline=NL).write(xml)
    meta[NEW] = {"file": NEW + ".xml", "title": NEW_TITLE, "tables": 1, "rows": nrow, "cols": 6}

    out = {}
    for k, m in ix.items():
        if k in (DROP, "별표56", "별표57", "별표58"):
            continue
        out[k] = m
    out.update(meta)
    io.open(INDEX, "w", encoding="utf-8", newline=NL).write(json.dumps(out, ensure_ascii=False, indent=1) + NL)
    print("\n적용하였습니다.")


if __name__ == "__main__":
    main()
