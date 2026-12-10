# -*- coding: utf-8 -*-
r"""작업규정 개정안 2판 제4편 제3장(무인비행장치 레이저측량)에 드론레이저측량 조문 초안을 반영한다.

  근거 : 07.연구진행\드론레이저측량\드론레이저측량_제3장_조문초안_2안_20261206.md
         (협의자료 2안, 연구책임자 모의 검토 승인, 2026. 12. 9. 다음 버전 정비 사항 반영)
  자료 : data\draft2025.json 의 next[0] 만 고친다. 1판(본판)은 건드리지 아니한다.

  고치는 것
    ㉠ 제124조(정의), 제125조(적용 및 준거)의 본문과 사유를 초안대로 고친다.
    ㉡ 제125조 뒤에 새 조 8개를 둔다. 편집기와 renumlib 가 조 번호를 차례로 다시
       매기므로 초안의 가지번호 제125조의2 부터 제125조의9 까지는 제126조부터
       제133조까지가 되고, 그 뒤의 조는 8씩 밀린다.
    ㉢ 별표 「드론레이저측량의 점밀도와 정확도 기준」을 별표 묶음 끝(별표 58)에 둔다.
       표 두 개(제130조 분류코드 표, 별표 58 표)는 data\objects\reg01 에 표 객체로 둔다.
    ㉣ 밀린 조를 부르는 본문 인용을 defstruct.remap_body 로 옮기고, 사유의
       「제N조가 됨」「에서 제N조로 바뀜」 문형만 고친다.
    ㉤ 장(제3장) 사유의 개정 사유 끝 줄과 개정 내용을 고치고 발주처 협의 쟁점을 더한다.

  python scripts\draft2025_rev2_dlsm.py            보기만
  python scripts\draft2025_rev2_dlsm.py --write    자료에 적는다 (이미 적용되었으면 멈춤)
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import renumlib                      # noqa: E402
from defstruct import remap_body     # noqa: E402

ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "data", "draft2025.json")
OBJ = os.path.join(ROOT, "data", "objects", "reg01")
MD = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "07.연구진행", "드론레이저측량",
                  "드론레이저측량_제3장_조문초안_2안_20261206.md")
WRITE = "--write" in sys.argv
NL = "\n"

T_CLASS, T_ANNEX = "t4320", "t4321"
ANNEX_TITLE = "드론레이저측량의 점밀도와 정확도 기준"
ANNEX_NO = 58          # 별표 묶음 끝에 붙인다 (renumlib 가 매기는 번호와 맞는지 확인함)
NEW_IDS = ["dlsm-plan", "dlsm-calib", "dlsm-gcp", "dlsm-traj", "dlsm-density",
           "dlsm-accuracy", "dlsm-class", "dlsm-product"]
ANNEX_ID = "nanx-별표-dlsm"
SHIFT = 8              # 새 조의 수
STAMP = "2026. 12. 6. 협의용 조문 초안(연구책임자 모의 검토 승인, 2026. 12. 9. 정비 사항 반영)"


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


# ── 초안 읽기 ─────────────────────────────────────────────
def sections(text, level):
    """'### 제목' 단위로 자른다 → [(제목, 줄들)]"""
    out, cur = [], None
    for ln in text.split("\n"):
        if ln.startswith("#" * level + " "):
            cur = (ln[level + 1:].strip(), [])
            out.append(cur)
        elif ln.startswith("#") and len(ln) - len(ln.lstrip("#")) < level:
            cur = None
        elif cur is not None:
            cur[1].append(ln)
    return out


def part(text, head):
    i = text.index("\n## " + head)
    j = text.find("\n## ", i + 1)
    return text[i:j if j > 0 else len(text)]


def md_table(lines):
    rows = []
    for ln in lines:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if all(re.fullmatch(r"-{3,}", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def split_tables(lines):
    """줄 묶음에서 표를 떼어 낸다 → [('t', rows) | ('l', 줄)]"""
    out, buf = [], []
    for ln in lines + [""]:
        if ln.startswith("|"):
            buf.append(ln)
            continue
        if buf:
            out.append(("t", md_table(buf)))
            buf = []
        out.append(("l", ln))
    return out


def renum_text(s):
    """초안의 가지번호와 별표 이름을 2판의 새 번호로"""
    s = re.sub(r"제125조의([2-9])", lambda m: "제%d조" % (124 + int(m.group(1))), s)
    return s


def body_annex(s):
    s = s.replace("별표 「%s」" % ANNEX_TITLE, "별표 %d" % ANNEX_NO)
    s = s.replace("제24조제3항의 별표 「측량기기의 종류별 요구 성능」", "별표 20")
    # 이 장 본문의 맨 「별표」 는 모두 새 별표를 가리킴
    s = re.sub(r"별표(?! ?\d)(?=(?:에서|의|를|에)? )", "별표 %d" % ANNEX_NO, s)
    s = re.sub(r"별표 %d (\d)호" % ANNEX_NO, r"별표 %d 제\1호" % ANNEX_NO, s)
    return s


def build_bodies(md):
    arts = []
    tables = {}
    for title, lines in sections(part(md, "조문"), 3):
        if title.startswith("별표"):
            continue
        m = re.match(r"제(\d+)조(?:의(\d))?\((.+)\)$", title)
        no = int(m.group(1)) + (int(m.group(2)) - 1 if m.group(2) else 0)
        out = []
        for kind, v in split_tables(lines):
            if kind == "t":
                tables[T_CLASS] = (v, "제%d조(점군분류) 분류코드" % no)
                out[-1] += '<img id="%s"></img>' % T_CLASS
            elif v.strip():
                out.append(v.rstrip())
        body = body_annex(renum_text(NL.join(out)))
        arts.append({"no": no, "title": m.group(3), "body": body})
    # 별표
    _, lines = next(s for s in sections(part(md, "조문"), 3) if s[0].startswith("별표"))
    out = []
    for kind, v in split_tables(lines):
        if kind == "t":
            tables[T_ANNEX] = (v, "별표 %d %s" % (ANNEX_NO, ANNEX_TITLE))
            out[-1] += '<img id="%s"></img>' % T_ANNEX
        elif v.strip():
            out.append(v.rstrip())
    annex = NL.join(out)
    annex = renum_text(annex)
    return arts, annex, tables


# ── 사유 ─────────────────────────────────────────────────
def bullets(lines):
    """'- a' / '  - b' 를 (깊이, 글) 로"""
    out = []
    for ln in lines:
        if not ln.strip():
            continue
        m = re.match(r"^( *)- (.*)$", ln)
        if m:
            out.append([len(m.group(1)) // 2, m.group(2)])
        elif ln.startswith("|"):
            out.append([9, ln])
        elif out:
            out[-1][1] += " " + ln.strip()
    return out


def table_lines(rows):
    head = rows[0]
    res = []
    for r in rows[1:]:
        res.append("* %s: %s" % (r[0], "; ".join("%s는 %s" % (h, c) for h, c in zip(head[1:], r[1:]))))
    return res


def build_reason(lines, now_rule, content):
    items = bullets(lines)
    problem, why, basis, rel, tbl = [], [], [], [], []
    mode = None
    for depth, text in items:
        if depth == 9:
            tbl.append(text)
            continue
        if depth == 0:
            if text.startswith("개정 사유"):
                mode = "why"
                continue
            if text.startswith("근거"):
                mode = "basis"
                rest = text.split(":", 1)[1].strip() if ":" in text else ""
                if rest:
                    basis.append(rest)
                continue
            if text.startswith("하위 규정 개정안과의 관계") or text.startswith("정리 사항"):
                rel.append(text)
                mode = None
                continue
        if mode == "why":
            (why if problem else problem).append(text)
        elif mode == "basis":
            basis.append(text)
    if tbl:
        rel.extend(table_lines(md_table(tbl)))
    fix = lambda s: renum_text(s).replace("제126조", "제134조")
    sec = ["[변경 사유]", "", "○ 현행 규정:", "", "* " + now_rule, "",
           "○ 현행의 문제:", ""] + ["* " + fix(x) for x in problem] + [
           "", "○ 관련 근거:", ""] + ["* " + fix(x) for x in basis] + \
          [fix(x) if x.startswith("* ") else "* " + fix(x) for x in rel] + [
           "", "○ 개정 사유:", ""] + ["* " + fix(x) for x in why] + [
           "", "○ 개정 내용:", ""] + ["* " + x for x in content] + [""]
    return NL.join(sec)


def build_reasons(md):
    res = {}
    for title, lines in sections(part(md, "조문별 개정 사유와 근거"), 3):
        res[re.sub(r"\s*\[.*\]$", "", title)] = lines
    return res


def issues(md):
    text = part(md, "발주처 협의 쟁점")
    i = text.index("### 쟁점 목록")
    j = text.index("### ○○ 자리표시 목록")
    out = []
    for depth, t in bullets(text[i:j].split(NL)[1:]):
        out.append(("* " if depth == 0 else "  - ") + renum_text(t))
    return out


# ── 표 객체 ───────────────────────────────────────────────
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def table_xml(tid, rows, article):
    x = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<table id="%s" article="%s" rows="%d" cols="%d" source="드론레이저측량 조문 초안(2026. 12. 6.)">'
         % (tid, esc(article), len(rows), len(rows[0]))]
    for r, row in enumerate(rows):
        x.append("  <row>")
        for c, cell in enumerate(row):
            h = ' header="1"' if r == 0 else ""
            x.append('    <cell col="%d" row="%d"%s>%s</cell>' % (c, r, h, esc(renum_text(cell))))
        x.append("  </row>")
    x.append("</table>")
    return NL.join(x) + NL


# ── 장 사유 ───────────────────────────────────────────────
CH_OLD_WHY = ("* 「무인비행장치 측량 작업규정」과 「수치표고모형의 구축 및 관리 등에 관한 규정」"
              "(종전의 「항공레이저측량 작업규정」)이 이미 규율하는 분야이므로 작업방법을 새로 "
              "적지 아니하고 그 규정을 가리키는 조문 하나만 둠.")
CH_NEW_WHY = ("* 「무인비행장치 측량 작업규정」 제20조제1항 단서가 가리키던 「항공레이저측량 작업규정」은 "
              "2022년 전부개정으로 「수치표고모형의 구축 및 관리 등에 관한 규정」이 되어 국토지리정보원장의 "
              "1m, 5m 격자 구축에만 적용되므로, 드론레이저측량의 합격 기준을 둘 규정이 없음.\n"
              "* 협의자료 2안에 따라 합격 기준(적용, 계획, 장비 검정, 조정점과 검증점, 코스 간 점검, 점밀도, "
              "정확도, 점군분류, 성과)은 이 장에 두고, 작업 절차와 서식은 2027년 개정을 준비 중인 "
              "「무인비행장치 측량 작업규정」에 맡김.")
CH_OLD_CONTENT = "* 이 장에 조문 1개를 둔다 — 신설 1개."


def main():
    md = io.open(MD, encoding="utf-8").read()
    doc = json.load(io.open(SRC, encoding="utf-8"))
    tree = doc["next"][0]["tree"]
    if any(n.get("id") in NEW_IDS for n in walk(tree)):
        raise SystemExit("이미 반영되어 있습니다 (%s) —— 멈춥니다." % NEW_IDS[0])

    chap = next(n for n in walk(tree) if n.get("id") == "dc4-3")
    d124 = next(n for n in chap["children"] if n.get("id") == "def-4-3")
    a125 = next(n for n in chap["children"] if n.get("id") == "n4-3-1")
    assert (d124["no"], a125["no"]) == (124, 125), (d124["no"], a125["no"])
    grp = next(n for n in tree if n.get("isAnnex") and n.get("annexGubun") == "별표")
    assert len(grp["children"]) == ANNEX_NO - 1, len(grp["children"])

    arts, annex_body, tables = build_bodies(md)
    rs = build_reasons(md)
    rkey = {a["no"]: k for k in rs for a in arts
            if re.sub(r"\(.*", "", renum_text(k)) == "제%d조" % a["no"]}
    assert len(rkey) == 10, rkey

    def now_of(n):
        m = re.search(r"○ 현행 규정:\n\n\* (.+)", n.get("reason") or "")
        return m.group(1) if m else "없음 — 신설 조문."

    before = {id(n): n.get("no") for n in walk(tree) if n.get("level") == "조"}

    # ㉠ 제124조, 제125조
    for node, a in ((d124, arts[0]), (a125, arts[1])):
        node["title"] = a["title"]
        node["body"] = a["body"]
        node["reason"] = build_reason(rs[rkey[a["no"]]], now_of(node),
                                      ["제%d조를 %s대로 고침." % (a["no"], STAMP)])
    # ㉡ 새 조 8개
    new = []
    for nid, a in zip(NEW_IDS, arts[2:]):
        new.append({"id": nid, "level": "조", "no": a["no"], "branch": 0, "title": a["title"],
                    "status": "신설", "legacyNo": "", "body": a["body"],
                    "reason": build_reason(rs[rkey[a["no"]]], "없음 — 신설 조문.",
                                           ["현행 규정에 없던 사항을 제%d조(%s)로 새로 정함. 근거는 %s."
                                            % (a["no"], a["title"], STAMP)]),
                    "sourceRef": None, "history": []})
    i = chap["children"].index(a125)
    chap["children"][i + 1:i + 1] = new

    # ㉢ 별표 58
    akey = next(k for k in rs if k.startswith("별표"))
    anx = {"id": ANNEX_ID, "level": "조", "no": 0, "branch": 0, "title": ANNEX_TITLE,
           "status": "신설", "legacyNo": "", "body": annex_body,
           "reason": build_reason(rs[akey], "없음 —— 현행 규정에는 이 표가 없다.",
                                  ["별표 %d로 새로 둠. 근거는 %s." % (ANNEX_NO, STAMP)]),
           "sourceRef": None, "history": [], "collapsed": True,
           "annexRef": {"gubun": "별표", "no": str(ANNEX_NO)}}
    grp["children"].append(anx)

    renumlib.renumber(tree)
    assert [n["no"] for n in new] == list(range(126, 134)), [n["no"] for n in new]
    assert anx["annexRef"]["no"] == str(ANNEX_NO)

    # ㉣ 인용 옮기기
    move = {}
    for n in walk(tree):
        if n.get("level") == "조" and id(n) in before and before[id(n)] != n.get("no"):
            move[before[id(n)]] = n.get("no")
    assert all(b - a == SHIFT for a, b in move.items()), "밀린 폭이 8이 아님"
    mine = {id(n) for n in new} | {id(d124), id(a125), id(anx)}
    log = []
    for n in walk(tree):
        if id(n) in mine or not n.get("body"):
            continue
        n["body"] = remap_body(n["body"], move, log, "%s" % (n.get("id")))
    rlog = 0
    for n in walk(tree):
        if n.get("level") != "조" or id(n) not in before or not n.get("reason"):
            continue
        old, cur = before[id(n)], n.get("no")
        if old == cur:
            continue
        r = n["reason"]
        r2 = re.sub(r"제%d조가 됨" % old, "제%d조가 됨" % cur, r)
        r2 = re.sub(r"에서 제%d조로 바뀜" % old, "에서 제%d조로 바뀜" % cur, r2)
        if r2 != r:
            rlog += 1
            n["reason"] = r2

    # ㉤ 장 사유
    cr = chap["reason"]
    assert cr.count(CH_OLD_WHY) == 1 and cr.count(CH_OLD_CONTENT) == 1
    cr = cr.replace(CH_OLD_WHY, CH_NEW_WHY).replace(
        CH_OLD_CONTENT, "* 이 장에 조문 10개를 둔다 — 제124조와 제125조를 고치고, 제126조부터 "
        "제133조까지 8개를 새로 둠. 별표 %d를 새로 둠. 근거는 %s." % (ANNEX_NO, STAMP))
    cr = cr.rstrip() + "\n\n○ 발주처 협의 쟁점(확정 전 확인할 것):\n\n" + NL.join(issues(md)) + "\n"
    chap["reason"] = cr

    # 보고
    print("고친 조 : 제124조(%s), 제125조(%s)" % (d124["title"], a125["title"]))
    for n in new:
        print("새 조   : 제%d조(%s) 항 %d개" % (n["no"], n["title"], len(re.findall(r"(?m)^[①-⑳]", n["body"]))))
    print("새 별표 : 별표 %s %s" % (anx["annexRef"]["no"], anx["title"]))
    print("밀린 조 : %d개 (제%d조 ~ 제%d조, 8씩)" % (len(move), min(move), max(move)))
    print("옮긴 본문 인용 : %d곳" % len(log))
    for w, a, b in log[:60]:
        print("   %s : 제%d조 → 제%d조" % (w, a, b))
    print("고친 사유(조 번호 문형) : %d조" % rlog)
    left = [(n["id"], m.group(0)) for n in walk(tree) for m in
            re.finditer(r"제125조의\d|별표 「%s」" % ANNEX_TITLE, (n.get("body") or "") + (n.get("reason") or ""))]
    print("남은 가지번호 또는 별표 이름 인용 :", left or "없음")

    if not WRITE:
        print("\n제124조 본문 앞부분:\n" + d124["body"][:300])
        print("\n제130조 본문 앞부분:\n" + new[4]["body"][:300])
        print("\n별표 본문:\n" + anx["body"])
        print("\n자료에 적으려면 --write 를 붙이십시오.")
        return

    ixp = os.path.join(OBJ, "index.json")
    ix = json.load(io.open(ixp, encoding="utf-8"))
    for tid, (rows, article) in tables.items():
        if tid in ix or os.path.exists(os.path.join(OBJ, tid + ".xml")):
            raise SystemExit("표 객체 %s 가 이미 있습니다 —— 멈춥니다." % tid)
    for tid, (rows, article) in tables.items():
        io.open(os.path.join(OBJ, tid + ".xml"), "w", encoding="utf-8", newline=NL).write(
            table_xml(tid, rows, article))
        ix[tid] = {"kind": "table", "article": article, "rows": len(rows), "cols": len(rows[0]),
                   "preview": " | ".join(rows[0])}
    io.open(ixp, "w", encoding="utf-8", newline="").write(json.dumps(ix, ensure_ascii=False))
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n담았습니다 —— draft2025.json next[0], 표 객체 %s" % ", ".join(tables))


if __name__ == "__main__":
    main()
