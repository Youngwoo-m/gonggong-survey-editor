# -*- coding: utf-8 -*-
r"""개정(안)과 신구대조표를 Form 폴더의 양식에 얹어 짓는다.

여태는 HTML 을 지어 한/글에게 넘겼다. 그러면 서식이 한/글의 짐작이 된다.
여기서는 양식 파일의 문단과 표 칸을 본으로 삼아 복제하며 글만 채운다.

  개정(안)      Form\01.개정안\[양식] 규정 개정(안).hwpx
  신구대조표     Form\02.신구대조표\[양식] 규정.신구대조표.hwpx

양식을 뜯어 보니 문단 종류마다 문단모양이 정해져 있었다.

    고시번호  paraPr 3   ← 첫 문단이라 쪽 설정(secPr)을 이고 있다
    제목      paraPr 29
    장 제목   paraPr 1
    조문      paraPr 25  ← 조 제목과 첫 문장이 한 줄
    호(1. 2.) paraPr 8
    항(① ②)  paraPr 31
    부칙      paraPr 1

그래서 종류마다 본을 하나씩 떠 두고 조 수만큼 복제한다. 규정이 달라져도
조 수만 달라질 뿐 서식은 양식 그대로다.
"""
import difflib
import io
import os
import re

import formfill as FF

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.dirname(os.path.dirname(ROOT))          # …\2026.공공측량.품관원

# 양식과 자료가 어디 있는지. 이 컴퓨터에서는 Form 폴더와 data 폴더지만, 웹에서
# 받은 꾸러미 안에서 돌 때에는 꾸러미가 제 안의 자리를 알려 준다.
FORM = os.environ.get("FORM_DIR") or os.path.join(BASE, "Form")
DATA = os.environ.get("DATA_DIR") or os.path.join(ROOT, "data")


def _tpl(sub, name):
    """양식 파일 찾기 — 하위 폴더에 있어도, 바로 밑에 있어도 찾는다"""
    p = os.path.join(FORM, sub, name)
    if os.path.exists(p):
        return p
    flat = os.path.join(FORM, name)
    return flat if os.path.exists(flat) else p


TPL_DRAFT = _tpl("01.개정안", "[양식] 규정 개정(안).hwpx")
TPL_COMPARE = _tpl("02.신구대조표", "[양식] 규정.신구대조표.hwpx")
TPL_REASON = _tpl("03.개정사유서", "[양식] 작업규정 개정안_개정사유서.hwpx")

RE_IMG = re.compile(r"<img\s+id=\"([^\"]+)\">\s*</img>|<img\s+id=\"([^\"]+)\"\s*/?>")
RE_PROV = re.compile(r"<prov[^>]*>.*?</prov>", re.S)

RE_CHAP = re.compile(r"^제\d+장")
RE_ART = re.compile(r"^제\d+조")
RE_ITEM = re.compile(r"^\d+\.")
RE_CLAUSE = re.compile(r"^[①-⑳]")


# ────────────────────────────────── 갈래 나누기
def top_paras(f):
    """맨 바깥 문단만 — 표 안의 문단은 빼고"""
    out, last = [], -1
    for p in f.paras():
        if p[0] >= last:
            out.append(p)
            last = p[1]
    return out


def protos(f):
    """양식에서 종류마다 본을 하나씩 뜬다"""
    tops = top_paras(f)
    P = {"tops": tops, "head": tops[0][5]}
    for _s, _e, _pp, _cp, t, blk, nested in tops:
        if nested and "tbl" not in P:
            P["tbl"] = blk
        if not t and "blank" not in P:
            P["blank"] = blk
        if RE_CHAP.match(t) and "chap" not in P:
            P["chap"] = blk
        elif RE_ART.match(t) and "art" not in P:
            P["art"] = blk
        elif RE_ITEM.match(t) and "item" not in P:
            P["item"] = blk
        elif RE_CLAUSE.match(t) and "clause" not in P:
            P["clause"] = blk
        elif t == "부칙" and "supp" not in P:
            P["supp"] = blk
    P.setdefault("clause", P.get("item"))
    P.setdefault("item", P.get("art"))
    P.setdefault("blank", P.get("item"))
    P.setdefault("supp", P.get("chap"))
    # 제목은 첫 문단 다음의 글 있는 문단 가운데 장ㆍ조가 아닌 것
    for _s, _e, _pp, _cp, t, blk, nested in tops[1:]:
        if t and not nested and not RE_CHAP.match(t) and not RE_ART.match(t):
            P["title"] = blk
            break
    return P


def body_lines(text):
    """조문 본문 → [줄] · 표 자리는 ('tbl', id) 로"""
    t = RE_PROV.sub("", str(text or ""))
    out, last = [], 0
    for m in RE_IMG.finditer(t):
        for s in t[last:m.start()].split("\n"):
            if s.strip():
                out.append(s.strip())
        out.append(("tbl", m.group(1) or m.group(2)))
        last = m.end()
    for s in t[last:].split("\n"):
        if s.strip():
            out.append(s.strip())
    return out


def line_proto(P, s):
    if RE_CLAUSE.match(s):
        return P["clause"]
    if RE_ITEM.match(s):
        return P["item"]
    return P["item"]


# ────────────────────────────────── 본문 속 개체 (표ㆍ수식)
#
# 조문 본문에는 <img id="…"> 로 개체 자리가 박혀 있고, 실제 내용은 objects\
# 에 XML 로 있다. 두 가지다.
#
#     <table>     263개   행과 칸
#     <equation>    9개   한/글 수식 script 가 그대로 들어 있다
#
# 여태 표만 되살리고 수식은 말없이 빠뜨렸다. 수식은 아래 본을 써서 한/글
# 수식 개체로 되살린다.

def object_src(oid, regid):
    """개체 XML 을 찾아 읽는다 — 못 찾으면 None"""
    cand = [os.path.join(DATA, "objects", rid, oid + ".xml")
            for rid in (regid, "draftUav", "draft2025", "reg01", "reg12")]
    cand.append(os.path.join(DATA, "objects", oid + ".xml"))   # 꾸러미는 평평하다
    for p in cand:
        if os.path.exists(p):
            return io.open(p, encoding="utf-8").read()
    return None


# 한/글 수식 개체의 본. Form\09.현행원본\공공측량 작업규정(2025).hwpx 에서
# 그대로 떠 왔다 — 그 파일이 이 수식들의 출처다. script 만 갈아 끼운다.
EQ_PROTO = (
    '<hp:equation id="{id}" zOrder="{z}" numberingType="EQUATION"'
    ' textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" lock="0"'
    ' dropcapstyle="None" version="Equation Version 60" baseLine="66"'
    ' textColor="#000000" baseUnit="1000" lineMode="CHAR" font="HYhwpEQ">'
    '<hp:sz width="{w}" widthRelTo="ABSOLUTE" height="2250"'
    ' heightRelTo="ABSOLUTE" protect="0"/>'
    '<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1"'
    ' allowOverlap="0" holdAnchorAndSO="0" vertRelTo="PARA" horzRelTo="PARA"'
    ' vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
    '<hp:outMargin left="56" right="56" top="0" bottom="0"/>'
    "<hp:shapeComment>수식입니다.</hp:shapeComment>"
    "<hp:script>{s}</hp:script></hp:equation>")

_eq_no = [0]


def object_equation(P, oid, regid):
    """objects 의 <equation> → 한/글 수식을 담은 <hp:p>. 못 만들면 None"""
    src = object_src(oid, regid)
    if not src or "<equation" not in src:
        return None
    m = re.search(r"<script>(.*?)</script>", src, re.S)
    if not m:
        m = re.search(r"<readable>(.*?)</readable>", src, re.S)
    if not m:
        return None
    script = m.group(1).strip()
    _eq_no[0] += 1
    # 폭은 글자 수로 어림한다 — 한/글이 열 때 다시 잰다
    eq = EQ_PROTO.format(id=1990000000 + _eq_no[0], z=100 + _eq_no[0],
                         w=max(2000, len(script) * 500), s=script)
    proto = FF.strip_seg(P["item"])
    i = proto.find(">") + 1
    r = re.search(r"<hp:run\b[^>]*?/?>", proto)
    run = r.group(0) if r else '<hp:run charPrIDRef="0">'
    if run.endswith("/>"):
        run = run[:-2] + ">"
    return proto[:i] + run + eq + "</hp:run></hp:p>"


def parse_table(src):
    """개체 XML → (칸 폭 목록, 총폭, [[칸…]])

    칸은 {t, col, cs, rs, head} 다. cs/rs 는 병합 칸 수, head 는 머리 칸."""
    tag = re.search(r"<table\s[^>]*>", src)
    cw, tw = None, None
    if tag:
        m = re.search(r'cw="([^"]*)"', tag.group(0))
        if m:
            cw = [int(v) for v in m.group(1).split(",") if v.strip().isdigit()]
        m = re.search(r'tw="(\d+)"', tag.group(0))
        if m:
            tw = int(m.group(1))
    rows = []
    for r in re.findall(r"<row>(.*?)</row>", src, re.S):
        cells = []
        for m in re.finditer(r"<cell([^>]*)>(.*?)</cell>", r, re.S):
            a, t = m.group(1), m.group(2)
            def num(k, d=1):
                g = re.search(r'\b%s="(\d+)"' % k, a)
                return int(g.group(1)) if g else d
            cells.append({"t": FF.unesc(t), "col": num("col", len(cells)),
                          "cs": num("colspan"), "rs": num("rowspan"),
                          "head": num("header", 0) == 1})
        if cells:
            rows.append(cells)
    return cw, tw, rows


def fit_widths(cw, ncol, rows, body):
    """칸 폭을 정한다 — 원본 폭이 있으면 그것을, 없으면 글 길이로 나눈다.

    어느 쪽이든 합계가 본문폭을 넘지 않게 줄인다. 여태는 본 표(4열)의 폭을
    되풀이해 붙여, 열이 많은 표가 본문폭을 세 곱절까지 넘었다."""
    if cw and len(cw) == ncol and sum(cw) > 0:
        w = list(cw)
    else:
        avg = []
        for i in range(ncol):
            xs = [len(c["t"]) for r in rows for c in r
                  if c["col"] == i and c["cs"] == 1]
            avg.append(max(sum(xs) / len(xs), 3) if xs else 3)
        tot = sum(avg) or 1
        w = [max(1200, int(a * body / tot)) for a in avg]
    s = sum(w)
    if s > body:                       # 넘치면 비율을 지키며 줄인다
        w = [max(900, int(v * body / s)) for v in w]
    w[-1] += (body if sum(w) > body else sum(w)) - sum(w)
    return w


def object_table(P, oid, regid, body=45356):
    """objects 에 담아 둔 표 → 양식의 표를 본으로 삼은 <hp:p>

    원본의 칸 폭과 병합(colspan/rowspan)과 머리 칸을 그대로 살린다."""
    src = object_src(oid, regid)
    if src is None or "<table" not in src or "tbl" not in P:
        return None
    cw, _tw, rows = parse_table(src)
    if not rows:
        return None
    ncol = max((c["col"] + c["cs"] for r in rows for c in r), default=1)
    w = fit_widths(cw, ncol, rows, body)

    blk = P["tbl"]
    span = FF.table_span(blk)
    if not span:
        return None
    tbl = blk[span[0]:span[1]]
    trs = FF.top_rows(tbl)
    head_proto = FF.RowProto(trs[0])
    data_proto = FF.RowProto(trs[1] if len(trs) > 1 else trs[0])

    made = []
    for ri, cells in enumerate(rows):
        pr = head_proto if (ri == 0 or any(c["head"] for c in cells)) else data_proto
        spec = []
        for c in cells:
            i = min(c["col"], ncol - 1)
            # 병합된 칸의 폭은 아우른 열의 폭을 더한 것이다
            wid = sum(w[i:i + c["cs"]]) or w[i]
            paras = [x for x in str(c["t"]).split("\n")] or [""]
            body_xml = "".join(FF.remake(pr.para_proto(i), [(None, x.strip())])
                               for x in paras)
            spec.append({"body": body_xml, "col": i, "cs": c["cs"],
                         "rs": c["rs"], "w": wid, "head": c["head"]})
        made.append(pr.make_spec(ri, spec))

    # 표 자체의 폭과 열 수도 실제에 맞춘다
    tbl2 = re.sub(r'(\bcolCnt=")\d+(")', r"\g<1>" + str(ncol) + r"\g<2>", tbl, count=1)
    tbl2 = re.sub(r'(<hp:sz width=")\d+(")', r"\g<1>" + str(sum(w)) + r"\g<2>",
                  tbl2, count=1)
    return (blk[:span[0]] + FF.retable(tbl2, "".join(made), len(rows))
            + blk[span[1]:])


# ────────────────────────────────── 개정(안)
def build_draft(dst, tree, regname, regid, meta, supp=None, walk=None):
    """조문 전문을 양식에 얹는다 → 만든 파일 길"""
    f = FF.Form(TPL_DRAFT)
    P = protos(f)
    org = (meta or {}).get("org") or "국토지리정보원"
    kind = (meta or {}).get("kind") or "고시"

    # 첫 문단은 쪽 설정(secPr)을 이고 있으므로 글자만 바꾼다
    out = [FF.retext(P["head"], "%s %s 제○○○○-○○○○호" % (org, kind)),
           FF.remake(P["blank"], []),
           FF.remake(P["title"], [(None, "%s 개정(안)" % regname)])]

    # 조문 본문에 쓸 보통 글씨 — 호(1. 2. …) 문단의 글자모양을 가져다 쓴다
    m = re.search(r'charPrIDRef="(\d+)"', P.get("item") or "")
    body_char = m.group(1) if m else None

    only_annex = set()
    for _d, x in walk(tree):
        ch = x.get("children") or []
        if ch and all(c.get("annexRef") for c in ch):
            only_annex.add(id(x))

    for _d, x in walk(tree):
        if x.get("isDeleted") or x.get("status") == "삭제" or x.get("annexRef"):
            continue
        if id(x) in only_annex:
            continue
        lv, no, ti = x.get("level"), x.get("no"), x.get("title") or ""
        if lv in ("편", "장", "절", "관"):
            out.append(FF.remake(P["chap"], [(None, "제%s%s %s" % (no, lv, ti))]))
            continue
        if lv != "조":
            continue
        br = "의%s" % x["branch"] if x.get("branch") else ""
        lead = "제%s조%s(%s)" % (no, br, ti)
        lines = body_lines(x.get("body"))
        # 조 제목 뒤에 첫 줄을 이어 붙인다 — 고시의 꼴이다
        first = ""
        if lines and not isinstance(lines[0], tuple):
            first = lines.pop(0)
        # 굵게 하는 것은 조 번호와 제목까지다. 이어 붙인 본문은 보통 글씨로
        # 둔다 — 현행 고시가 그렇게 되어 있다.
        runs = [(None, lead)]
        if first:
            runs.append((body_char, " " + first))
        out.append(FF.remake(P["art"], runs))
        for s in lines:
            if isinstance(s, tuple):
                # 표인지 수식인지는 개체 XML 을 보고 가린다
                t = object_table(P, s[1], regid) or object_equation(P, s[1], regid)
                if t:
                    out.append(t)
                else:
                    out.append(FF.remake(line_proto(P, "x"),
                                         [(None, "[개체 %s 를 찾지 못했습니다]"
                                           % s[1])]))
                continue
            out.append(FF.remake(line_proto(P, s), [(None, s)]))

    if supp:
        out.append(FF.remake(P["blank"], []))
        out.append(FF.remake(P["supp"], [(None, "부칙")]))
        for a in ([supp] if isinstance(supp, str) else supp):
            for ln in str(a).split("\n"):
                if ln.strip():
                    out.append(FF.remake(P["art"], [(None, ln.strip())]))

    tops = P["tops"]
    f.xml = f.xml[:tops[0][0]] + "".join(out) + f.xml[tops[-1][1]:]
    return f.save(dst)


# ────────────────────────────────── 신구대조표
KEEP, LONG = 3, 7


def _tok(s):
    return [t for t in re.split(r"(\s+)", str(s or "")) if t != ""]


def _words(ts):
    return [t for t in ts if not t.isspace()]


def _shrink_line(ts, first, last):
    w = _words(ts)
    if len(w) <= LONG:
        return "".join(ts)
    lead = ts[0] if ts[0].isspace() else ""
    rear = ts[-1] if len(ts) > 1 and ts[-1].isspace() else ""
    head = "" if first else " ".join(w[:KEEP]) + " "
    tail = "" if last else " " + " ".join(w[-KEEP:])
    return lead + head + "_" + tail + rear


def _shrink(ts, first, last):
    """그대로인 도막을 _ 로 줄인다 —— 줄마다 따로 줄여 항 안의 호가 한 줄로 뭉치지 않게"""
    if not any("\n" in t for t in ts):
        return _shrink_line(ts, first, last)
    out, cur, k = "", [], 0
    for t in ts:
        if "\n" in t:
            out += _shrink_line(cur, first and k == 0, False) if cur else ""
            out += t
            cur, k = [], k + 1
        else:
            cur.append(t)
    if cur:
        out += _shrink_line(cur, False, last)
    return out


def _coalesce(ops, a):
    """고친 도막 사이에 낀 공백뿐인 도막을 합친다 — 붉은 조각이 잘게 쪼개지지 않게"""
    out, i = list(ops), 1
    while i < len(out) - 1:
        t, i1, i2, _j1, _j2 = out[i]
        if (t == "equal" and not _words(a[i1:i2])
                and out[i - 1][0] != "equal" and out[i + 1][0] != "equal"):
            p, n = out[i - 1], out[i + 1]
            out[i - 1:i + 2] = [("replace", p[1], n[2], p[3], n[4])]
            continue
        i += 1
    return out


def diff_runs(was, now, red):
    """(현행 runs, 수정(안) runs) — 그대로인 데는 _ 로 줄이고 새 글은 붉게.

    사례가 적어 둔 표기 원칙 그대로다 —
      「변경 없는 부분은 "_"로 생략 표기, 개정안 문구는 붉은색 표시」"""
    a, b = _tok(was), _tok(now)
    ops = _coalesce(
        difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes(), a)
    old, new = [], []
    for i, (tag, i1, i2, j1, j2) in enumerate(ops):
        first, last = i == 0, i == len(ops) - 1
        if tag == "equal":
            piece = _shrink(a[i1:i2], first, last)
            old.append((None, piece))
            new.append((None, piece))
        else:
            if i1 < i2:
                old.append((None, "".join(a[i1:i2])))
            if j1 < j2:
                new.append((red, "".join(b[j1:j2])))
    return old, new


def split_paras(runs):
    """줄바꿈에서 문단을 가른다 → [[(글자모양, 글), …], …]"""
    out, cur = [], []
    for cid, t in runs:
        parts = str(t).split("\n")
        for k, s in enumerate(parts):
            if k:
                out.append(cur)
                cur = []
            if s:
                cur.append((cid, s))
    out.append(cur)
    return [p for p in out if p] or [[]]


CIRC = "".join(chr(c) for c in range(0x2460, 0x2474))      # ①…⑳
RE_HANG_REF = re.compile(r"(?<!조)제(\d+)항")
_REG = {}


def _reg_index(regid):
    """현행 규정의 조 → (제목, 본문). 개정안에 현행 본문(wasBody)을 담지 않은
    조가 많아, 현행 칸을 채우려면 현행 규정 자료에서 조 번호로 찾아야 한다."""
    if regid in _REG:
        return _REG[regid]
    idx = {}
    p = os.path.join(DATA, "%s.json" % regid)
    if regid and os.path.exists(p):
        import json

        def walk_(ns):
            for n in ns:
                yield n
                yield from walk_(n.get("children") or [])
        for n in walk_(json.load(io.open(p, encoding="utf-8")).get("tree") or []):
            if n.get("level") == "조" and not n.get("annexRef"):
                key = "제%s조%s" % (n.get("no"), "의%s" % n["branch"] if n.get("branch") else "")
                idx.setdefault(key, (n.get("title") or "", n.get("body") or ""))
    _REG[regid] = idx
    return idx


def _hangs(body):
    """본문을 항(①…)마다 끊는다 → [(항 표시, 글)] —— 호(1. 2.)는 앞 항에 붙는다.
    ① 앞의 글이나 항이 없는 조는 표시가 빈 한 덩이다."""
    out = []
    for ln in str(body or "").split("\n"):
        if ln[:1] in CIRC or not out:
            out.append([ln[:1] if ln[:1] in CIRC else "", ln])
        else:
            out[-1][1] += "\n" + ln
    return [(m, t) for m, t in out if t.strip()]


RE_DEF_TERM = re.compile(r'["“]([^"”]+)["”]\s*(?:이)?란')


def _def_index(tree, walk):
    """개정안의 정의 조문 → {용어: "제N조(제목)"} —— 삭제한 항이 정의였으면
    그 정의를 이어받은 조를 찾는 데 쓴다."""
    idx = {}
    for _d, x in walk(tree):
        if x.get("level") != "조" or x.get("annexRef") or x.get("status") == "삭제" \
                or x.get("isDeleted"):
            continue
        br = "의%s" % x["branch"] if x.get("branch") else ""
        name = "제%s조%s(%s)" % (x.get("no"), br, x.get("title") or "")
        for t in RE_DEF_TERM.findall(x.get("body") or ""):
            idx.setdefault(re.sub(r"\s+", "", t), name)
        for _m, t in _hangs(x.get("body")):
            idx.setdefault("__hangs__", []).append((name, _m, _bare(t)))
    return idx


def _moved_to(text, hangs, jo):
    """삭제한 항의 글과 가장 닮은 항을 찾는다 → "제N조(제목)", "이 조 제N항" 또는 None"""
    import difflib
    a = _bare(text)
    if len(a) < 15:
        return None
    best, who = 0.0, None
    for name, mk, b in hangs:
        if name.split("(")[0] == jo:
            if not mk:
                continue
            name = "이 조 제%d항" % (CIRC.index(mk) + 1)
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        if sm.real_quick_ratio() < 0.6 or sm.quick_ratio() < 0.6:
            continue
        r = sm.ratio()
        if r > best:
            best, who = r, name
    return who if best >= 0.6 else None


def _del_hang_why(o, why_all, defs, jo):
    """삭제한 항의 행에 적을 개정 사유 (2026-12-14 삭제 사유 규칙: 삭제 행도
    개정 사유 칸을 비우지 아니한다). 그 항을 가리키는 사유 줄, 삭제나 이관을
    말하는 사유 줄, 정의를 이어받은 조의 순서로 찾고, 없으면 기본 문장을 둔다."""
    mark, text = o[0], o[1]
    n = CIRC.index(mark) + 1 if mark in CIRC else 0
    hit = [s for s in why_all if n and str(n) in RE_HANG_REF.findall(s)
           and (not re.search(r"현행 제\d+항", s) or ("현행 제%d항" % n) in s)]
    if not hit:
        hit = [s for s in why_all if re.search(r"삭제|옮|이관|이어받|통합|「정의」|정의를|정의\(", s)
               and not re.search(r"제\d+조가 제\d+조가 됨", s)
               and all(int(k) == n for k in re.findall(r"현행 제(\d+)항", s))]
    moved = _moved_to(text, defs.get("__hangs__") or [], jo)
    if moved:
        hit = [("삭제 이유: 이 항의 내용을 %s으로 옮김" % moved) if moved.startswith("이 조")
               else ("삭제 이유: 이 항의 내용을 %s로 옮겨 그 조에서 정함" % moved)] + hit
    m = RE_DEF_TERM.search(text)
    if m:
        to = defs.get(re.sub(r"\s+", "", m.group(1)))
        if to and to.split("(")[0] != jo:
            hit = ["삭제 이유: 「%s」의 정의를 %s로 옮겨 정의 조문에서 한꺼번에 정함" % (m.group(1), to)] \
                + [s for s in hit if not s.startswith("삭제 이유: 이 항의 내용을")]
        elif not hit:
            hit = ["삭제 이유: 「%s」의 정의를 이 조의 개별 항에 두지 아니하고 정의 조문으로 모아 정함" % m.group(1)]
    if not hit:
        hit = ["삭제 이유: 현행 %s를 삭제함. 내용의 정리는 이 조의 개정 사유와 같음"
               % ("제%d항" % n if n else "본문")]
    return hit[:HANG_WHY]


def _bare(t):
    t = t.strip()
    return re.sub(r"\s+", " ", t[1:] if t[:1] in CIRC else t).strip()


def _pair(olds, news):
    """현행 항과 개정안 항을 내용으로 짝짓는다 → [(현행 항|None, 개정안 항|None)]"""
    a, b = [_bare(t) for _, t in olds], [_bare(t) for _, t in news]
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            out += [(olds[i], news[j]) for i, j in zip(range(i1, i2), range(j1, j2))]
            continue
        i, j = i1, j1
        while i < i2 or j < j2:
            if i < i2 and j < j2 and difflib.SequenceMatcher(
                    None, a[i], b[j], autojunk=False).ratio() >= 0.4:
                out.append((olds[i], news[j]))
                i, j = i + 1, j + 1
            elif i < i2 and (j >= j2 or i2 - i >= j2 - j):
                out.append((olds[i], None))
                i += 1
            else:
                out.append((None, news[j]))
                j += 1
    return out


def _span(marks):
    marks = [m for m in marks if m]
    if not marks:
        return ""
    return marks[0] + " " if len(marks) == 1 else "%s ~ %s " % (marks[0], marks[-1])


def _hanging(f, pid, width):
    """있는 문단모양을 본떠 내어쓰기를 준 새것 → 새 id"""
    m = re.search(r'<hh:paraPr\b[^>]*\bid="%s"[^>]*>.*?</hh:paraPr>' % pid, f.hdr, re.S)
    blk = m.group(0)
    ids = [int(i) for i in re.findall(r'<hh:paraPr\b[^>]*\bid="(\d+)"', f.hdr)]
    new = str(max(ids) + 1)
    blk = re.sub(r'(\bid=")\d+(")', r"\g<1>" + new + r"\g<2>", blk, count=1)
    blk = re.sub(r'<hc:intent value="-?\d+"', '<hc:intent value="-%d"' % width, blk)
    i = f.hdr.rfind("</hh:paraProperties>")
    f.hdr = f.hdr[:i] + blk + f.hdr[i:]
    f.hdr = re.sub(r'(<hh:paraProperties itemCnt=")(\d+)(")',
                   lambda m2: m2.group(1) + str(int(m2.group(2)) + 1) + m2.group(3),
                   f.hdr, count=1)
    return new


HEAD_WHY = 6        # 조 머리 행에 싣는 사유 줄 수
HANG_WHY = 4        # 항 행마다 싣는 사유 줄 수


def _solid_border(f):
    """양식 header 에서 사방이 가는 실선인 테두리 번호를 찾는다(없으면 None)"""
    h = getattr(f, "hdr", "")
    for m in re.finditer(r'<hh:borderFill id="(\d+)".*?</hh:borderFill>', h, re.S):
        sides = re.findall(r'<hh:(left|right|top|bottom)Border type="([A-Z_]+)" width="([^"]+)"', m.group(0))
        if len(sides) == 4 and all(t == "SOLID" and w == "0.12 mm" for _s, t, w in sides):
            return m.group(1)
    return None


def build_compare(dst, tree, regname, regid, walk, reason_lines):
    """신구대조표를 양식에 얹는다 → (만든 파일 길, 대조한 조 수)

    조마다 머리 행(조 번호와 제목) 하나에 항마다 행 하나씩 짓는다. 셋째 칸에는
    그 행의 개정 사유를 맞대어 적는다 —— 사유 가운데 「제N항」 을 가리키는 줄은
    그 항의 행에, 나머지는 머리 행에 둔다.

      ㆍ 현행 본문은 개정안에 담긴 것(wasBody)을 먼저, 없으면 현행 규정 자료에서
        조 번호로 찾는다.
      ㆍ 그대로인 항은 「(생략)」 과 「(현행과 같음)」 으로 줄이고, 잇따르면 묶는다.
        번호만 바뀐 항은 「(현행 제N항과 같음)」.
      ㆍ 조 전체가 그대로면 머리 행에 「(본문 생략)」 만 적는다.
      ㆍ 삭제한 조는 현행 본문 전부와 「<삭 제>」."""
    f = FF.Form(TPL_COMPARE)
    tops = top_paras(f)
    title = tops[0][5]
    tblp = next(p[5] for p in tops if p[6])

    span = FF.table_span(tblp)
    tbl = tblp[span[0]:span[1]]
    trs = FF.top_rows(tbl)
    # 본으로 쓸 행은 칸 안에 표가 없는 것을 고른다. 양식의 몇몇 행은 칸 안에
    # 또 표를 담고 있어(시료 보존방법 표 따위) 본으로 삼으면 그 표까지 딸려
    # 온다.
    head_row = trs[0]
    plain = next((t for t in trs[1:] if "<hp:tbl " not in t), trs[1])
    data = FF.RowProto(plain)
    # 양식의 첫 본문 행은 머리 행과 맞닿아 위 선이 이중선이다. 그 행을 본으로 모든 행을
    # 찍으면 항마다 이중선이 생기므로, 본의 칸 테두리를 양식의 가는 실선(사방 0.12 mm)으로
    # 바꾼다. 이중선은 머리 행 아래에만 남는다 (2026. 12. 18.)
    solid = _solid_border(f)
    if solid:
        data.tcs = [re.sub(r'borderFillIDRef="\d+"', 'borderFillIDRef="%s"' % solid, tc, count=1)
                    for tc in data.tcs]
    body_char = re.search(r'charPrIDRef="(\d+)"', data.para_proto(2)).group(1)
    head_char = re.search(r'charPrIDRef="(\d+)"', head_row).group(1)
    red = f.new_charpr(body_char, textColor="#FF0000")
    red_head = f.new_charpr(head_char, textColor="#FF0000")
    # 사유 칸 —— ○ 다음 줄이 글머리표 뒤에 맞도록 내어쓴다(11pt 에서 ○ 와 빈칸)
    why_proto = data.para_proto(2)
    pid = re.search(r'paraPrIDRef="(\d+)"', why_proto).group(1)
    why_proto = why_proto.replace('paraPrIDRef="%s"' % pid,
                                  'paraPrIDRef="%s"' % _hanging(f, pid, 1500), 1)
    reg = _reg_index(regid)
    defs = _def_index(tree, walk)

    # 본으로 뜬 문단의 글자모양은 굵다 —— 양식에서 그 자리가 소제목이라
    # 그렇다. 본문은 보통 글씨(개정 사유 칸의 글자모양)로 맞춘다.
    def plainly(runs):
        return [(cid or body_char, t) for cid, t in runs]

    def paras(col, runs_list):
        return "".join(FF.remake(data.para_proto(col), plainly(r)) for r in runs_list)

    def text_paras(col, text, cid=None):
        return paras(col, [[(cid, ln)] for ln in str(text).split("\n") if ln.strip()])

    def why_paras(lines):
        return "".join(FF.remake(why_proto, [(body_char, "○ " + s)]) for s in lines)

    rows, n_art = [head_row], 0

    def add(c0, c1, why):
        # 칸에는 문단이 하나는 있어야 한다 —— 비면 한/글이 문서를 열지 못한다
        cells = [c or FF.remake(data.para_proto(i), [])
                 for i, c in enumerate([c0, c1, why_paras(why)])]
        rows.append(data.make(len(rows), cells))

    def clean(s):
        return RE_IMG.sub("[표]", RE_PROV.sub("", s or ""))

    for _d, x in walk(tree):
        if x.get("level") != "조" or x.get("annexRef"):
            continue
        st = x.get("status") or "유지"
        if st == "유지" and not x.get("legacyNo"):
            continue
        n_art += 1
        br = "의%s" % x["branch"] if x.get("branch") else ""
        jo = "제%s조%s" % (x.get("no"), br)
        legacy = (x.get("legacyNo") or "").replace(" ", "")
        old_title, old_body = reg.get(legacy, ("", ""))
        was = clean(x.get("wasBody") or old_body)
        now = clean(x.get("body"))
        deleted = st == "삭제" or x.get("isDeleted")

        # 사유 —— 「제N항」 을 가리키는 줄은 그 항으로
        why_all = list(reason_lines(x) or [st])
        by_hang, head_why = {}, []
        new_marks = {m for m, _ in _hangs(now)}
        for s in why_all:
            hit = next((CIRC[int(k) - 1] for k in RE_HANG_REF.findall(s)
                        if 0 < int(k) <= len(CIRC) and CIRC[int(k) - 1] in new_marks), None)
            # 「현행 제N항」 은 현행 번호이므로 개정안의 같은 번호 항에 붙이지 아니한다
            if hit and not deleted and not re.search(r"현행 제\d+항", s):
                by_hang.setdefault(hit, []).append(s)
            else:
                head_why.append(s)

        # 머리 행
        if legacy:
            oh = [(head_char, "%s(%s)" % (legacy, old_title) if old_title else legacy)]
        else:
            oh = [(head_char, "<신 설>")]
        if deleted:
            nh = [(red_head, "<삭 제>")]
        elif not legacy:
            nh = [(red_head, "%s(%s)" % (jo, x.get("title") or ""))]
        else:
            nh = [(red_head if jo != legacy else head_char, jo), (head_char, "(")]
            if old_title and old_title != (x.get("title") or ""):
                nh.append((red_head, x.get("title") or ""))
            else:
                nh.append((head_char, x.get("title") or ""))
            nh.append((head_char, ")"))

        olds, news = _hangs(was), _hangs(now)
        if deleted:
            add(FF.remake(data.para_proto(0), oh) + text_paras(0, was),
                FF.remake(data.para_proto(1), nh), head_why[:HEAD_WHY] or why_all[:HEAD_WHY])
            continue
        if legacy and not olds:          # 현행 본문을 찾지 못한 조 —— 짝을 짓지 아니한다
            add(FF.remake(data.para_proto(0), oh) + text_paras(0, "(현행 본문을 자료에서 찾지 못함)"),
                FF.remake(data.para_proto(1), nh) + text_paras(1, now),
                why_all[:HEAD_WHY])
            continue
        pairs = _pair(olds, news) if legacy else [(None, h) for h in news]
        same_all = legacy and pairs and all(
            o and nw and o[0] == nw[0] and _bare(o[1]) == _bare(nw[1]) for o, nw in pairs)
        if same_all or not pairs:
            c0 = FF.remake(data.para_proto(0), oh)
            c1 = FF.remake(data.para_proto(1), nh)
            if same_all:
                c0 += text_paras(0, "(본문 생략)")
                c1 += text_paras(1, "(본문은 현행과 같음)")
            add(c0, c1, (head_why + [s for v in by_hang.values() for s in v])[:HEAD_WHY])
            continue
        add(FF.remake(data.para_proto(0), oh), FF.remake(data.para_proto(1), nh),
            head_why[:HEAD_WHY])

        group = []                       # 잇따르는 그대로인 항

        def flush():
            if group:
                add(text_paras(0, _span(group) + "(생략)"),
                    text_paras(1, _span(group) + "(현행과 같음)"),
                    [s for m in group for s in by_hang.get(m, [])][:HANG_WHY])
                group.clear()

        for o, nw in pairs:
            if o and nw and _bare(o[1]) == _bare(nw[1]):
                if o[0] == nw[0]:
                    group.append(nw[0])
                    continue
                flush()                  # 번호만 바뀐 항
                add(text_paras(0, (o[0] + " " if o[0] else "") + "(생략)"),
                    FF.remake(data.para_proto(1), [(red, nw[0]), (body_char, " (현행 제%d항과 같음)"
                                                              % (CIRC.index(o[0]) + 1))]),
                    by_hang.get(nw[0], [])[:HANG_WHY])
                continue
            flush()
            if o and nw:
                # 항 번호는 떼어 견주고 앞에 다시 붙인다 —— 첫 줄이 「_」 로 줄어도
                # 번호는 남아야 하고, 번호가 바뀌었으면 붉게 보여야 한다
                ot, nt = o[1], nw[1]
                if o[0]:
                    ot = ot[1:].lstrip()
                if nw[0]:
                    nt = nt[1:].lstrip()
                ow, nwr = diff_runs(ot, nt, red)
                po, pn = split_paras(ow), split_paras(nwr)
                if o[0]:
                    po[0] = [(None, o[0] + " ")] + po[0]
                if nw[0]:
                    pn[0] = [(red if nw[0] != o[0] else None, nw[0]), (None, " ")] + pn[0]
                add(paras(0, po), paras(1, pn), by_hang.get(nw[0], [])[:HANG_WHY])
            elif o:
                add(text_paras(0, o[1]), text_paras(1, (o[0] + " " if o[0] else "") + "<삭 제>", red),
                    _del_hang_why(o, why_all, defs, jo))
            else:
                add(text_paras(0, "<신 설>"), text_paras(1, nw[1], red),
                    by_hang.get(nw[0], [])[:HANG_WHY])
        flush()

    newtbl = FF.retable(tbl, "".join(rows), len(rows))
    # 제목 문단도 쪽 설정(가로쪽)을 이고 있다 —— 글자만 바꾼다
    body = (FF.retext(title, "[붙임] %s 일부 개정(안) 신ㆍ구대조표" % regname)
            + FF.remake(title, [(body_char,
                                 "표기 원칙 — 항마다 칸을 나눔, 변경 없는 부분은 “_”로 생략 표기, "
                                 "그대로인 항은 (생략)과 (현행과 같음), 개정안 문구는 붉은색 표시")])
            + tblp[:span[0]] + newtbl + tblp[span[1]:])
    f.xml = f.xml[:tops[0][0]] + body + f.xml[tops[-1][1]:]
    return f.save(dst), n_art


# ────────────────────────────────── 개정사유서
#
# 양식(Form\03.개정사유서)의 문단 종류는 이렇다.
#
#     제목        paraPr 71   ← 첫 문단이라 쪽 설정을 이고 있다
#     절 제목     paraPr 8    (1. 개정 목적 …)
#     항 제목     paraPr 2    (가. 나. …)
#     본문        paraPr 42
#     개조식      paraPr 7    (6. 기대 효과)
#     빈 줄       paraPr 1
#     표 4개                  (2절ㆍ3절ㆍ4절ㆍ5절)
#
# 사람이 쓴 원고가 있으면 그것을 얹는 편이 낫다(Report\scripts\build_from_form.py).
# 여기서 짓는 것은 원고가 아직 없을 때 — 자료에서 뽑을 수 있는 데까지 채운다.
# 6ㆍ7절도 사유에 적어 둔 [이익]ㆍ[예상 반론] 을 모아 줄글로 짓는다.
# 재료가 없는 규정에서만 '사람이 씁니다' 라는 자리표시가 남는다.

REASON_PP = {"title": "71", "sec": "8", "sub": "2",
             "body": "42", "bullet": "7", "blank": "1"}


def pagebreak(xml):
    """이 문단부터 새 쪽에서 시작하게 한다.

    양식의 「5. 별표 개정 및 신설 사유」와 「6. 기대 효과」 문단에는
    pageBreak="1" 이 붙어 있다. 그런데 절 제목의 본은 「1. 개정 목적」에서
    뜨므로(paraPr 8 가운데 첫째) 그 표가 딸려오지 아니한다. 그대로 두면
    5절 표의 마지막 칸이 6절 제목 위로 넘어와 어색해진다."""
    i = xml.find(">")
    head = xml[:i]
    if 'pageBreak="0"' in head:
        return head.replace('pageBreak="0"', 'pageBreak="1"', 1) + xml[i:]
    return xml


def reason_protos(f):
    """개정사유서 양식에서 종류마다 본을 뜬다 → (본 사전, 표 본 넷, 문단들)"""
    tops = top_paras(f)
    P, tbl = {}, []
    for _s, _e, pp, _cp, _t, blk, nested in tops:
        if nested:
            tbl.append(blk)
            continue
        for k, v in REASON_PP.items():
            if pp == v and k not in P:
                P[k] = blk
    P.setdefault("sub", P.get("sec"))
    P.setdefault("bullet", P.get("body"))
    P.setdefault("blank", P.get("body"))
    return P, tbl, tops


def _tbl_of(blk, rows, widths_from=1):
    """표 본 하나 → 행을 갈아 끼운 <hp:p>. rows 는 [[칸 글, …], …] (첫 줄이 머리)"""
    span = FF.table_span(blk)
    tbl = blk[span[0]:span[1]]
    trs = FF.top_rows(tbl)
    head = FF.RowProto(trs[0])
    data = FF.RowProto(trs[min(widths_from, len(trs) - 1)])
    made = []
    for ri, cells in enumerate(rows):
        pr = head if ri == 0 else data
        cols = []
        for ci, c in enumerate(cells):
            lines = c if isinstance(c, list) else [c]
            cols.append("".join(FF.remake(pr.para_proto(ci), [(None, str(x))])
                                for x in (lines or [""])))
        made.append(pr.make(ri, cols))
    return blk[:span[0]] + FF.retable(tbl, "".join(made), len(rows)) + blk[span[1]:]


# ────────────────────────────────── 6ㆍ7절
#
# 여태 이 두 절은 '사람이 씁니다' 라는 자리표시만 두었다. 줄글이라 자료에서
# 뽑을 수 없다고 보았기 때문이다. 그런데 자료를 뜯어 보니 쓸 것이 있었다.
#
#   [이익] 줄       조문 사유마다 '누구에게 무엇이 나아지는가' 를 적어 두었다
#                   (성과심사 74줄 — 심사수탁기관 30ㆍ수행자 18ㆍ시행자 17 …)
#   [예상 반론] 줄  '(우려) … / (답) …' 으로 타당성을 이미 따져 두었다 (42줄)
#   분야와 설명     '관련 근거' 에 적힌 분야별 주요 개정 내용 (무인비행장치 8분야)
#   통계와 부칙     무엇을 얼마나 고쳤는지, 언제부터 어떻게 적용하는지
#
# 그것을 모아 적는다. **없는 말은 짓지 아니한다** — 재료가 없는 규정은
# 통계와 분야만으로 적고, 더 채워야 할 곳은 그렇다고 밝힌다.

BENEFIT = "[이익]"
OBJECT = "[예상 반론]"


def _lines_of(tree, walk, head):
    """사유에서 그 표로 시작하는 줄만 거둔다"""
    out = []
    for _d, x in walk(tree):
        for ln in str(x.get("reason") or "").split("\n"):
            s = ln.strip().lstrip("*").strip()
            if s.startswith(head):
                out.append(s[len(head):].strip())
    return out


def _uniq(xs):
    seen, out = set(), []
    for x in xs:
        k = re.sub(r"\s+", "", x)
        if k and k not in seen:
            seen.add(k)
            out.append(x)
    return out


def _hasjong(ch):
    """받침이 있는가 — 조사를 고르려는 것이다"""
    if not ch:
        return False
    c = ord(ch) - 0xAC00
    return 0 <= c <= 11171 and c % 28 != 0


def _ro(ch):
    """'로' 인가 '으로' 인가 — 받침이 없거나 ㄹ 이면 '로'"""
    if not ch:
        return "로"
    c = ord(ch) - 0xAC00
    if not (0 <= c <= 11171):
        return "로"
    jong = c % 28
    return "로" if jong in (0, 8) else "으로"


def _nomid(s):
    """가운데점을 쉼표로 바꾼다.

    변경 사유의 문체에서는 가운데점을 쓰지 아니한다. 다만 아래아(ㆍ)는
    '별표ㆍ별지' 처럼 이름의 일부이므로 건드리지 아니한다."""
    t = str(s or "")
    for a in (" · ", " ·", "· ", "·"):
        t = t.replace(a, ", ")
    while ", ," in t:
        t = t.replace(", ,", ",")
    return t.strip()


def _asline(name, what):
    """표 칸의 명사 나열을 한 줄의 개조식 문장으로 만든다"""
    w = _nomid(what).rstrip(" .,;")
    return "%s — %s%s" % (name, w, "을 담음." if _hasjong(w[-1:]) else "를 담음.")


def part_changes(tree, walk, regid):
    """편별 '주요 변화' — 본문에 박힌 표에서 끌어온다.

    작업규정은 제1편 본문에 개편안의 편별 구성표를 달고 있다. 머리가
    「개편안 편 | 조문 수 | … | 주요 변화」이고, 편마다 무엇이 달라지는지가
    한 칸에 적혀 있다. [이익] 줄이 없는 규정에서는 이것이 가장 든든한
    기대 효과의 재료다.

    표를 못 찾으면 빈 목록을 돌려준다 — 없는 말을 짓지 아니한다."""
    if not regid:
        return []
    ids = []
    for _d, x in walk(tree):
        if x.get("level") in ("편", "장"):
            ids += re.findall(r'<img id="([\w.-]+)"', str(x.get("body") or ""))
    out = []
    for oid in ids:
        p = os.path.join(DATA, "objects", regid, oid + ".xml")
        if not os.path.exists(p):
            continue
        t = io.open(p, encoding="utf-8").read()
        rows = []
        for r in re.findall(r"<row>(.*?)</row>", t, re.S):
            cells = [re.sub(r"\s+", " ",
                            re.sub(r"<[^>]*>", "", c)).strip()
                     for c in re.findall(r"<cell[^>]*>(.*?)</cell>", r, re.S)]
            if cells:
                rows.append(cells)
        if len(rows) < 2:
            continue
        head = rows[0]
        # '주요 …' 라는 머리 칸이 있는 표만 쓴다
        col = next((i for i, h in enumerate(head) if h.startswith("주요")), -1)
        if col < 0:
            continue
        for r in rows[1:]:
            if len(r) <= col:
                continue
            name, what = r[0].strip(), r[col].strip()
            # 합계 줄과 별표 줄은 편이 아니다
            if not name or not what or name.startswith(("합계", "별표", "별지")):
                continue
            out.append(_asline(name, what))
        if out:
            break
    return out


# 「음」 으로 끝나되 '는다' 가 아니라 '다' 로 맺는 것들 — 형용사와 존재사다.
_PLAIN_UM = ("있음", "없음", "적음", "작음", "많음", "높음", "낮음", "같음",
             "좋음", "옳음", "넓음", "밝음", "굵음", "얕음", "깊음")
# 규칙으로 풀리지 아니하는 것들 — ㅂ불규칙과 르불규칙, 그리고 「…함」 이
# 동사가 아니라 형용사인 것들이다(확보함→확보한다 이지만 분명함→분명하다).
_IRREG = {"쉬움": "쉽다", "어려움": "어렵다", "가벼움": "가볍다",
          "무거움": "무겁다", "다름": "다르다", "빠름": "빠르다",
          "분명함": "분명하다", "명확함": "명확하다", "가능함": "가능하다",
          "필요함": "필요하다", "충분함": "충분하다", "적절함": "적절하다",
          "동일함": "동일하다", "유리함": "유리하다", "편리함": "편리하다",
          "안전함": "안전하다", "간편함": "간편하다", "정확함": "정확하다",
          "확실함": "확실하다", "무리함": "무리하다", "타당함": "타당하다"}


def _narrate(s):
    """개조식 명사형 종결을 서술형으로 바꾼다 — 「…정해짐」 을 「…정해진다」 로.

    받침이 ㅁ 이나 ㄻ 이면 그것을 ㄴ 으로 갈고 '다' 를 붙인다(됨→된다,
    짐→진다, 듦→든다, 함→한다, 앎→안다, 섬→선다). 「음」 으로 끝나는 것은
    형용사와 존재사면 '다', 그 밖에는 '는다' 로 맺는다.
    규칙에 맞지 아니하는 것은 손대지 아니한다 — 어설피 고치는 것보다 낫다."""
    t = str(s or "").strip()
    if not t:
        return t
    dot = t.endswith(".")
    if dot:
        t = t[:-1].rstrip()
    if not t:
        return str(s or "").strip()
    for w, v in _IRREG.items():
        if t.endswith(w):
            return t[:-len(w)] + v + "."
    for w in _PLAIN_UM:
        if t.endswith(w):
            return t[:-1] + "다."
    if t.endswith("음"):
        return t[:-1] + "는다."
    ch = t[-1]
    if not ("가" <= ch <= "힣"):
        return t + ("." if dot else "")
    code = ord(ch) - 0xAC00
    jong = code % 28
    if jong not in (16, 10):               # 16 = ㅁ, 10 = ㄻ
        return t + ("." if dot else "")
    return t[:-1] + chr(0xAC00 + code - jong + 4) + "다."     # 4 = ㄴ


def benefits(tree, walk, st, fds, regid=None):
    """6. 기대 효과 — 대상마다 한 문단씩 줄글로"""
    out = []
    # ㉠ 조문 사유에 적어 둔 [이익] — 누구에게 돌아가는지로 묶는다
    box, order = {}, []
    for b in _uniq(_lines_of(tree, walk, BENEFIT)):
        who, _sep, what = b.partition("—")
        who, what = who.strip(), what.strip()
        if not what:                       # 대상 없이 적은 줄
            who, what = "", b.strip()
        if who not in box:
            box[who] = []
            order.append(who)
        box[who].append(what)
    # 대상마다 한 문단으로 묶는다 — 「대상 — 내용」 줄이 스무 개 넘게 늘어서면
    # 무엇이 누구에게 돌아가는지가 되레 보이지 아니한다.
    for who in order:
        bits = [_narrate(x) for x in box[who][:4]]      # 한 대상에 넷까지
        bits = [b for b in bits if b]
        if not bits:
            continue
        # 「국토지리정보원에게는」 은 말이 되지 아니한다 — 「에게」 는 사람에게만
        # 걸린다. 「(으)로서는」 은 사람에게도 기관에게도 걸린다.
        nm = who.replace("/", ", ")
        out.append(("%s%s서는 다음과 같은 이익이 있다. %s"
                    % (nm, _ro(nm[-1:]), " ".join(bits)))
                   if who else " ".join(bits))

    # ㉡ [이익] 이 없으면 분야별 주요 개정 내용으로 적는다
    if not out:
        for name, desc, _ns in fds:
            if name == "그 밖의 조문 정비" or not desc:
                continue
            out.append(_narrate("%s 분야에서는 %s" % (name, desc)))

    # ㉡′ 분야도 적혀 있지 아니하면 편별 '주요 변화' 표를 끌어온다
    if not out:
        out += [_narrate(x) for x in part_changes(tree, walk, regid)]

    # ㉢ 어느 경우에나 구조가 얼마나 달라지는지는 세어 적을 수 있다.
    #    셋을 따로 늘어놓지 아니하고 마지막 한 문단으로 모은다.
    n_new = st.get("신설", 0)
    n_edit = st.get("수정", 0) + st.get("이동·수정", 0)
    n_anx = st.get("별표신설", 0) + st.get("별표수정", 0)
    tail = []
    # 0인 항목은 빼고 쓴다 — "조문 0개를 새로 두고" 는 읽히지 아니한다
    if n_new and n_edit:
        tail.append("조문 %d개를 새로 두고 %d개를 고쳐, 흩어져 있던 기준을 "
                    "한 체계로 모았다." % (n_new, n_edit))
    elif n_new:
        tail.append("조문 %d개를 새로 두어, 흩어져 있던 기준을 한 체계로 "
                    "모았다." % n_new)
    elif n_edit:
        tail.append("조문 %d개를 고쳐, 흩어져 있던 기준을 한 체계로 모았다."
                    % n_edit)
    if n_anx:
        tail.append("별표ㆍ별지 %d종을 새로 두거나 고쳐, 무엇을 재어 어디에 "
                    "적고 어떻게 판정하는지를 서식으로 못박았다." % n_anx)
    if st.get("삭제"):
        tail.append("현행 %d개 조를 없애 겹치거나 실효한 규정을 걷어 냈다."
                    % st["삭제"])
    if tail:
        out.append("규정의 구조로 보아도 달라지는 바가 뚜렷하다. "
                   + " ".join(tail))
    return [_nomid(x) for x in out]


def _nodename(x):
    """조문이나 별표를 부르는 이름 — 「제32조」ㆍ「별표 8」"""
    ref = x.get("annexRef") or {}
    if ref.get("no"):
        return "%s %s" % (ref.get("gubun") or "별표", ref.get("no"))
    return "제%s조" % x.get("no")


def _premises(tree, walk):
    """상위법령의 개정을 전제로 삼은 자리를 거둔다.

    사유에 「(전제)」 라 적어 두었거나 「… 개정이 전제」 라 한 줄이 있으면
    그 조문은 이 고시만 고쳐서는 효력을 가지지 못한다. 7절에서 밝혀야
    할 것이다 — 밝히지 아니하면 시행일을 정할 수 없다."""
    out = []
    for _d, x in walk(tree):
        for ln in str(x.get("reason") or "").split(chr(10)):
            t = ln.strip().lstrip("*·").strip()
            if t.startswith("(전제)") or "전제임" in t or "이 전제" in t:
                out.append(_nodename(x))
                break
    seen, uniq = set(), []
    for n in out:
        if n not in seen:
            seen.add(n)
            uniq.append(n)
    return uniq


def _annex_ready(tree, walk, regid=None):
    """새로 두는 별표ㆍ별지 가운데 서식을 갖춘 것을 센다 → (갖춘 수, 모두)

    서식은 마디의 본문에 글로 적혀 있기도 하고, 표로 지어
    objects/<규정>/annex/ 에 XML 로 놓여 있기도 하다. 둘 가운데 하나만 있어도 갖춘 것이다
    — 본문만 보면 별지 7 처럼 표로 지어 둔 것을 빠뜨린다."""
    got = all_ = 0
    for _d, x in walk(tree):
        ref = x.get("annexRef") or {}
        if not ref.get("no"):
            continue
        if (x.get("status") or "") not in ("신설", "별표신설"):
            continue
        all_ += 1
        if str(x.get("body") or "").strip():
            got += 1
        elif regid and os.path.exists(os.path.join(
                DATA, "objects", regid, "annex",
                "%s%s.xml" % (ref.get("gubun") or "별표", ref.get("no")))):
            got += 1
    return got, all_

def opinion(tree, walk, regname, st, fds, sup, regid=None):
    """7. 종합 의견 — 줄글 문단들"""
    out = []
    n_new = st.get("신설", 0)
    n_edit = st.get("수정", 0) + st.get("이동·수정", 0)
    n_move = st.get("이동", 0)
    n_del = st.get("삭제", 0)
    names = [n for n, _d, _x in fds if n != "그 밖의 조문 정비"]
    bits = ", ".join("%d개 %s" % (v, k) for k, v in
                     (("신설", n_new), ("수정", n_edit),
                      ("이동", n_move), ("삭제", n_del)) if v)
    # 조사는 마지막 낱말의 받침을 보고 고른다 — 받침이 없거나 ㄹ 이면 '로',
    # 그 밖에는 '으로'. 여태 늘 '삭제' 로 끝나 드러나지 아니하던 자리다.
    lead = ("이 개정은 「%s」을 조문 %s%s 정비하는 것이다."
            % (regname, bits, _ro(bits[-1:])) if bits else
            "이 개정은 「%s」의 별표ㆍ별지를 손보는 것이다." % regname)
    out.append(
        lead + "%s 개정의 내용은 상위법령과 다른 고시가 이미 정한 "
        "바를 따르거나, 현행 조문에 흩어져 있던 것을 한자리에 모은 것이므로, "
        "이 고시가 스스로 새로운 의무를 만드는 것은 아니다."
        % ((" 중심이 되는 것은 %s이다." % ", ".join(names[:6])) if names else ""))

    objs = _uniq(_lines_of(tree, walk, OBJECT))
    if objs:
        out.append(
            "개정안을 마련하면서 제기될 만한 우려 %d가지를 미리 따져 조문마다 "
            "적어 두었다. 부담이 늘어난다는 우려에는 그 부담이 이미 다른 "
            "규정이 요구하는 것이거나 예외를 함께 두었음을, 기준이 촘촘해진다는 "
            "우려에는 그 기준이 상위법령과 어긋나 있던 것을 맞춘 것임을 밝혔다. "
            "따라서 이 개정안은 시행에 무리가 없다고 본다." % len(objs))

    # 시행에 앞서 갖추어야 할 것 — 없는 말을 짓지 아니하고 자료에 적힌
    # 「(전제)」 와 별표 서식의 채움 상태만 옮긴다.
    pre = _premises(tree, walk)
    ready, whole = _annex_ready(tree, walk, regid)
    if pre:
        out.append(
            "다만 이 개정에는 상위법령이 함께 고쳐져야 효력을 가지는 것이 "
            "%d건 있다 — %s. 이들은 근거가 서기 전에는 시행할 수 없으므로 "
            "부칙에서 시행일을 따로 두고, 그때까지는 종전의 규정에 따르도록 "
            "한다. 시행규칙 개정을 함께 건의한다."
            % (len(pre), ", ".join(pre[:8])
               + (" 등" if len(pre) > 8 else "")))
    if whole:
        out.append(
            ("새로 두는 별표와 별지 %d건은 서식을 모두 갖추어 두었으므로, "
             "시행일이 오면 곧바로 쓸 수 있다." % whole) if ready >= whole else
            ("새로 두는 별표와 별지 %d건 가운데 %d건은 서식을 갖추었고 "
             "%d건은 아직 비어 있다. 시행 전에 그 서식을 갖추어야 한다."
             % (whole, ready, whole - ready)))

    if sup:
        lines = sup if isinstance(sup, list) else [str(sup)]
        head = " ".join(str(x) for x in lines)[:400]
        out.append("시행일과 경과조치는 부칙에서 정한다 — %s" % head)
    else:
        out.append(
            "시행일과 경과조치는 부칙에서 정한다. 이 개정은 작업방법과 서식을 "
            "함께 바꾸므로, 시행 전에 착수한 측량은 종전의 규정에 따를 수 "
            "있도록 하고, 준비 기간이 필요한 사항은 시행일을 따로 두는 것이 "
            "좋겠다. 부칙의 시행일은 발령 시점에 맞추어 확정한다.")
    return [_nomid(x) for x in out]


TODO_6 = ("〔사람이 씁니다〕 이 개정으로 무엇이 나아지는지 다섯 줄 안팎으로 "
          "적습니다 — 적용 범위, 정확도와 정합성, 성과의 추적성, 기관 사이의 "
          "인수인계, 재작업과 검수의 일관성.")
TODO_7 = ("〔사람이 씁니다〕 개정의 전체 취지와 타당성 판단을 두 문단 안팎으로 "
          "적습니다. 시행일과 경과조치에 관한 의견도 함께 적습니다.")


def build_reason(dst, tree, regname, walk, R, sup=None, regid=None,
                 annexid=None):
    """개정사유서를 양식에 얹는다 → (만든 파일 길, 담은 항목 수)

    R 은 사유 글을 뜯는 도구를 담은 모듈이다(genreport_hwpx). 여기서 곧바로
    들여오면 서로 물고 물리므로 부르는 쪽이 건네준다.

    regid 는 현행 규정의 자리(reg29 …)라 본문 속 표와 수식을 거기서 찾는다.
    annexid 는 개정안이 새로 지은 별표 서식이 놓인 자리(draftSimsa …)다.
    둘이 다르므로 따로 받는다 — 하나로 묶으면 새 별표를 찾지 못한다."""
    f = FF.Form(TPL_REASON)
    P, TB, tops = reason_protos(f)
    if len(TB) < 4:
        raise SystemExit("개정사유서 양식에서 표 넷을 찾지 못했습니다")

    st = R.stat_of(tree)
    fds = R.fields(tree)
    out = [FF.retext(P["title"], "%s 개정사유서" % regname)]

    def sec(t):
        x = FF.remake(P["sec"], [(None, t)])
        if t.startswith(("5.", "6.")):      # 양식이 새 쪽에서 시작하게 해 둔 절
            x = pagebreak(x)
        out.append(x)

    def body(t):
        out.append(FF.remake(P["body"], [(None, t)]))

    # ── 1. 개정 목적
    sec("1. 개정 목적")
    aim = []
    for _d, x in walk(tree):
        if x.get("level") == "조" and "목적" in (x.get("title") or ""):
            aim = R.uniq(R.clean(R.pick(R.reason_secs(x.get("reason")),
                                        R.SEC_WHY, R.SEC_WHAT)))
            break
    body("이 개정은 「%s」의 목적과 적용범위를 넓히고, 작업방법ㆍ장비기준ㆍ"
         "자료처리ㆍ성과품 제작ㆍ정확도 검증 및 품질관리 기준을 하나의 체계로 "
         "정비하기 위한 것이다." % regname)
    for a in aim[:4]:
        body(a)
    body("이 개정으로 고치는 조문은 %d개 조, 새로 두는 조문은 %d개 조이며, "
         "별표는 %d건을 고치고 %d건을 새로 둔다. 정비하는 분야는 %d가지다 — %s."
         % (st.get("수정", 0), st.get("신설", 0), st["별표수정"], st["별표신설"],
            len(fds), "ㆍ".join(x[0] for x in fds)))

    # ── 2. 개정 배경 및 필요성 : 분야마다 항을 세운다
    sec("2. 개정 배경 및 필요성")
    KA = "가나다라마바사아자차카타파하"
    rows2 = [["구분", "현황 및 문제점", "개정 필요성"]]
    for i, (name, desc, arts) in enumerate(fds):
        out.append(FF.remake(P["sub"], [(None, "%s. %s"
                                         % (KA[i] if i < len(KA) else str(i + 1), name))]))
        fresh = [a for a in arts if (a.get("status") or "") == "신설"]
        now = R.uniq([re.sub(r"^현행\s*", "", z) for a in arts
                      for z in R.clean(R.pick(R.reason_secs(a.get("reason")),
                                              R.SEC_NOW))])
        if desc:
            body(desc)
        body("이 분야에 걸리는 조문은 %s이다.%s"
             % (R.jo_list(arts),
                (" 이 가운데 %s은(는) 현행에 해당 조문이 없어 새로 둔다."
                 % R.jo_list(fresh)) if fresh else ""))
        ill = []
        if fresh:
            ill.append("현행에 해당하는 조문이 없다 — %s를 새로 둔다." % R.jo_list(fresh))
        ill += [z[:150] for z in now[:3]]
        rows2.append([name, ill or ["—"], [desc] if desc else ["—"]])
    out.append(_tbl_of(TB[0], rows2))

    # ── 3. 주요 개정 내용
    sec("3. 주요 개정 내용")
    rows3 = [["분야", "주요 개정 내용"]]
    for name, desc, arts in fds:
        what = R.uniq(R.clean([z for a in arts
                               for z in R.pick(R.reason_secs(a.get("reason")),
                                               R.SEC_WHAT)]))
        cell = ([desc] if desc else []) + ["해당 조문 — " + R.jo_list(arts)] + what[:8]
        rows3.append([name, cell])
    out.append(_tbl_of(TB[1], rows3))

    # ── 4. 조항별 개정 사유
    sec("4. 조항별 개정 사유")
    rows4 = [["조항", "개정 항목", "개정 사유"]]
    n = 0
    for _d, x in walk(tree):
        if x.get("annexRef") or x.get("level") != "조":
            continue
        rs = (x.get("reason") or "").strip()
        if not rs:
            continue
        n += 1
        br = "의%s" % x["branch"] if x.get("branch") else ""
        why = R.uniq(R.clean(R.pick(R.reason_secs(rs), R.SEC_WHAT))) \
            or R.uniq(R.clean(R.pick(R.reason_secs(rs), R.SEC_WHY)))
        rows4.append(["제%s조%s" % (x.get("no"), br),
                      x.get("title") or "",
                      ["- " + z for z in why[:6]] or [x.get("status") or "유지"]])
    out.append(_tbl_of(TB[2], rows4))

    # ── 5. 별표 개정 및 신설 사유
    sec("5. 별표 개정 및 신설 사유")
    rows5 = [["구분", "별표명", "조치", "개정 또는 신설 사유"]]
    for _d, x in walk(tree):
        a = x.get("annexRef")
        if not a:
            continue
        n += 1
        why = R.uniq(R.clean(R.pick(R.reason_secs(x.get("reason")),
                                    R.SEC_WHAT, R.SEC_WHY)))
        rows5.append(["%s %s" % (a.get("gubun") or "별표", a.get("no")),
                      x.get("title") or "",
                      x.get("status") or "유지",
                      ["- " + z for z in why[:5]] or ["—"]])
    out.append(_tbl_of(TB[3], rows5))

    # ── 6ㆍ7절 — 조문 사유의 [이익]ㆍ[예상 반론] 을 모아 줄글로 짓는다.
    #    여태 개조식 본(paraPr 7)에 얹었으나, 대상마다 한 문단으로 묶고
    #    나서는 줄글이므로 본문 본에 얹는다.
    sec("6. 기대 효과")
    got6 = benefits(tree, walk, st, fds, regid)
    for t in (got6 or [TODO_6]):
        body(t)

    sec("7. 종합 의견")
    got7 = opinion(tree, walk, regname, st, fds, sup, annexid or regid)
    for t in (got7 or [TODO_7]):
        body(t)

    f.xml = f.xml[:tops[0][0]] + "".join(out) + f.xml[tops[-1][1]:]
    return f.save(dst), n
