# -*- coding: utf-8 -*-
r"""개정안 2판(next[0])의 본문, 제목과 개정 사유에 남은 가운데점(·, ㆍ)을 정리한다.

  계기 : 2026. 12. 9. 사용자 지시. 프로젝트 글쓰기 규칙이 가운데점을 쓰지 아니하게 함.
  범위 : data\draft2025.json 의 next[0] 의 body, reason, title 만 고친다.
         1판, reg01.json 등 현행 원문, data\objects\, status 값(「이동·수정」은 화면 코드의
         열거값임), wasBody(현행 대조용), annexRef 파일 경로는 건드리지 아니한다.

  바꾸는 규칙
  1. 대등 나열은 쉼표로 바꾼다(「배치ㆍ수량」은 「배치, 수량」).
  2. 동작을 나타내는 말의 나열은 「및」으로 바꾼다(「설치ㆍ변경」은 「설치 및 변경」).
     같은 줄에 이미 「및」이 있으면 쉼표로 바꾼다.
  3. 쉼표로 이어지는 목록 안의 한 항목이거나 쉼표가 뜻을 흐리는 것은 「와, 과」로 바꾼다
     (「도로ㆍ교통 인접 환경」은 「도로와 교통 인접 환경」). 줄임말은 풀어 쓴다
     (「시ㆍ종점」은 「시점과 종점」).
  4. 서식의 〔 〕 적는 보기에서 칸을 가르는 「 · 」는 쉼표로(그 줄에 쉼표가 이미 있으면 「;」로)
     바꾼다. 다만 별지의 표 머리(┌ ├ └)를 따르는 표 줄의 「 · 」는 scripts\annexdoc.py 가
     칸을 가르는 기호이므로 그대로 둔다(바꾸면 hwpx 를 다시 지을 때 표가 서지 아니함).
     2026-12-10 첫 적용 때 「 │ 」로 바꾼 것은 --write 를 다시 하면 「 · 」로 되돌린다.

  남기는 것(보고 대상)
  - 법령, 고시 원문 표기: 「훈령ㆍ예규 등의 발령 및 관리에 관한 규정」, 「산업안전보건기준에
    관한 규칙」 제619조 제목(수립ㆍ시행), 「지방자치단체의 도로 및 상·하수도의 ...」 고시명.
  - 현행 원문 인용: 현행 제169조 제목, 현행 별표 16 제목, 측량기기 성능검사 규정 제7조 인용.
  - 상태 「유지」, 「이동」 조의 본문(현행 고시 글 그대로이므로 상태와 어긋나지 않게 둠).
  - 뜻이 애매한 것: 「3㎝ㆍS(㎞단위)」(연산자 불명, 현행도 같음), 별표 14 선 모양 「─── ㆍ ───」,
    「분산ㆍ공분산」 행렬(한 행렬의 이름), 장 사유의 상태 집계 「이동ㆍ수정 N개」(상태 열거값).

  실행
  python scripts\draft2025_rev2_middot.py                보기만 한다
  python scripts\draft2025_rev2_middot.py --report X.md  대응표를 md 로 낸다
  python scripts\draft2025_rev2_middot.py --write        자료에 적는다 (이미 적용되었으면 멈춤)
"""
import io
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "draft2025.json")
DOTS = "\u00b7\u318d"
FIELDS = ("body", "reason", "title")
HOLD_STATUS = ("유지", "이동")          # 이 상태의 body 는 현행 고시 글이라 둔다

# (이유, 정규식) — 이 자리는 그대로 둔다
PROTECT = [
    ("법령 원문", r"「훈령ㆍ예규 등의 발령 및 관리에 관한 규정」"),
    ("법령 원문", r"제619조\(밀폐공간 작업 프로그램의 수립ㆍ시행\)"),
    ("고시 원문", r"「지방자치단체의 도로 및 상·하수도의 시설물관리를 위한 범용프로그램의 기본설계서 및 품질인증기준」"),
    ("현행 원문 인용", r"제169조\(밀폐공간 작업 프로그램의 수립ㆍ시행\)"),
    ("현행 원문 인용", r"사진지도\(현지조사ㆍ모자이크ㆍ편집ㆍ원판제작\) 정확도 관리표"),
    ("외부 원문 인용", r"「온도ㆍ기압ㆍ습도 등을 보정」"),
    ("애매", r"3㎝ㆍS\(㎞단위\)"),
    ("애매", r"─── ㆍ ───"),
    ("애매", r"분산ㆍ공분산|분산행렬ㆍ공분산행렬"),
    ("상태 열거값", r"이동ㆍ수정 \d+개"),
]

TOKEN = re.compile(r"[0-9A-Za-z가-힣]*(?:[\u00b7\u318d][0-9A-Za-z가-힣]*)+")

# 낱말을 그대로 바꾸는 것 (줄임말, 「와/과」, 바꿔 쓴 것)
OVERRIDE = {
    "첫째·둘째": "첫째와 둘째",
    "내ㆍ외부": "내부 및 외부",
    "정ㆍ반의": "정과 반의",
    "정방향ㆍ반방향": "정방향과 반방향",
    "시ㆍ종점": "시점, 종점",            # 같은 줄에 「및」
    "종ㆍ횡단도": "종단도와 횡단도",      # 「수심도 및 종ㆍ횡단도」
    "편ㆍ장의": "편과 장의",
    "통합ㆍ삭제되어": "통합되거나 삭제되어",
    "교차ㆍ분기하거나": "교차하거나 분기하거나",
    "교차ㆍ분리되거나": "교차하거나 분리되거나",
    "위치ㆍ자세": "위치와 자세",
    "도심ㆍ주거": "도심과 주거",
    "도로ㆍ교통": "도로와 교통",
    "산악ㆍ급경사": "산악과 급경사",
    "하천ㆍ수변": "하천과 수변",
    "하천ㆍ수상": "하천과 수상",
    "건설ㆍ산업시설": "건설과 산업시설",
    "지하ㆍ밀폐공간": "지하와 밀폐공간",
    "유해ㆍ위험성": "유해성과 위험성",
    "심사·재심사의": "심사와 재심사의",
    "안전교육·훈련의": "안전교육과 훈련의",   # 제목, 같은 줄에 「및」
    "구조ㆍ기능검사": "구조 및 기능검사",
    "교육ㆍ훈련별": "교육 및 훈련별",
}
# 줄마다 달리 바꾸는 것: (줄에 든 글, 낱말, 바꿀 글)
LINE_OVERRIDE = [
    ("안전관리계획 및 안전교육ㆍ훈련에", "안전교육ㆍ훈련에", "안전교육과 훈련에"),
    ("파일의 형식ㆍ이름ㆍ좌표계,", "형식ㆍ이름ㆍ좌표계", "형식, 이름 및 좌표계"),
    ("(보정점ㆍ검사점과 조정점ㆍ검증점)", "보정점ㆍ검사점과", "보정점 및 검사점과"),
    ("(보정점ㆍ검사점과 조정점ㆍ검증점)", "조정점ㆍ검증점", "조정점 및 검증점"),
]
# 동작을 나타내는 말 — 「및」으로 잇는다 (같은 줄에 「및」이 있으면 쉼표)
ACTION = {
    "개발", "이용", "관리", "검토", "의결", "수립", "시행", "설치", "변경", "보존", "신설",
    "수정", "보완", "확대", "출력", "보고", "승인", "협의", "사용", "수익", "구입", "대여",
    "임차", "검교정", "점검", "유지", "철거", "하차", "계상", "정산", "교육", "훈련",
    "안전교육",
}
STRIP = re.compile(r"(하는|한다|할|한|된|되어|받을|을|를|이|가|은|는|의|에|과|와|에서|으로|로)$")


def is_action(w):
    for _ in range(3):
        if w in ACTION:
            return True
        w2 = STRIP.sub("", w)
        if w2 == w or not w2:
            return False
        w = w2
    return w in ACTION


def conv_token(tok, line):
    for has, t, new in LINE_OVERRIDE:
        if has in line and t == tok:
            return new
    if tok in OVERRIDE:
        return OVERRIDE[tok]
    parts = re.split("[" + DOTS + "]", tok)
    if all(p for p in parts) and all(is_action(p) for p in parts):
        if "및" not in line:
            return ", ".join(parts[:-1]) + " 및 " + parts[-1]
    return re.sub(r"\s*[" + DOTS + r"]\s*", ", ", tok)


ROW_NODES = ("nanx-별지-1", "nanx-별지-2", "nanx-별지-3")
ROWSEP = "\x02"


def conv_brackets(text, nid, log):
    """〔 〕 적는 보기 안의 「 · 」 칸 가름."""
    out, pos = [], 0
    for m in re.finditer(r"〔[^〔〕]*〕", text):
        blk = m.group()
        if not re.search(r" ·( |\n|$)|\n\s*· ", blk) and not re.search(r" · ", blk):
            continue
        before = [l.strip() for l in text[:m.start()].split("\n")]
        before = [l for l in before if l and l != "적는 보기"]
        row = nid in ROW_NODES and before and before[-1][:1] in "┌├└"
        new_lines = []
        for ln in blk.split("\n"):
            if row:
                # 별지 표 줄의 「 · 」는 scripts\annexdoc.py 가 칸을 가르는 기호라 둔다
                ln2 = re.sub(r" ·(?= |$)", ROWSEP, ln)
            else:
                sep = "; " if "," in ln else ", "
                ln2 = re.sub(r" · ", sep, ln)
                ln2 = re.sub(r" ·$", sep.rstrip(), ln2)
            new_lines.append(ln2)
        nb = "\n".join(new_lines)
        if row:
            log.append(("표 칸 가름(남김)", blk, blk.count("·")))
        elif nb != blk:
            log.append(("칸 가름 쉼표", blk, nb))
        if nb != blk:
            out.append(text[pos:m.start()])
            out.append(nb)
            pos = m.end()
    out.append(text[pos:])
    return "".join(out)


def convert(text, nid, log, held):
    # 1. 남길 자리를 가린다
    masks = []

    def mask(m, why):
        masks.append(m.group())
        held.append((why, m.group()))
        return "\x00%d\x01" % (len(masks) - 1)

    for why, pat in PROTECT:
        text = re.sub(pat, lambda m, w=why: mask(m, w), text)
    # 2. 〔 〕 칸 가름
    text = conv_brackets(text, nid, log)
    # 3. 줄마다 낱말
    lines = []
    for ln in text.split("\n"):
        def rep(m, ln=ln):
            tok = m.group()
            if not re.search("[" + DOTS + "]", tok):
                return tok
            new = conv_token(tok.strip(), ln)
            log.append(("낱말", tok.strip(), new))
            return new
        # 띄어 쓴 가운데점(「8조 ㆍ 「성과」」, 「)ㆍ」, 「」ㆍ「」)
        ln = re.sub(r"(?<=[」)]) ?[" + DOTS + r"] ?(?=[「0-9A-Za-z가-힣])", lambda m: (log.append(("낱말", m.group(), ", ")) or ", "), ln)
        ln = re.sub(r"(?<=[0-9가-힣]) [" + DOTS + r"] (?=「)", lambda m: (log.append(("낱말", m.group(), ", ")) or ", "), ln)
        ln = TOKEN.sub(rep, ln)
        lines.append(ln)
    text = "\n".join(lines)
    # 4. 가린 자리를 되돌린다
    text = re.sub(r"\x00(\d+)\x01", lambda m: masks[int(m.group(1))], text)
    return text.replace(ROWSEP, " ·")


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


def label(n):
    if n.get("annexRef"):
        a = n["annexRef"]
        return "%s %s" % (a.get("gubun"), a.get("no"))
    if n.get("no") and str(n.get("id", "")).startswith(("h", "dp", "dc")):
        return "%s(%s)" % (n.get("title"), n.get("id"))
    return "제%s조" % n.get("no") if n.get("no") else n.get("id")


def count(s):
    return sum(s.count(c) for c in DOTS) if isinstance(s, str) else 0


def main():
    write = "--write" in sys.argv
    report = sys.argv[sys.argv.index("--report") + 1] if "--report" in sys.argv else None
    raw = io.open(PATH, encoding="utf-8").read()
    doc = json.loads(raw)
    assert json.dumps(doc, ensure_ascii=False) == raw, "다시 적었을 때 같은 글이 아님"
    v2 = doc["next"][0]
    nodes = nodes_of(v2["tree"])
    if "통합되거나 삭제되어" in raw and "통합ㆍ삭제되어" not in json.dumps(v2, ensure_ascii=False):
        # 첫 적용(2026-12-10) 때 별지 표 줄의 칸 가름을 「 │ 」로 바꾼 것을 「 · 」로 되돌린다
        fixed = 0
        for n in nodes:
            if n.get("id") not in ROW_NODES:
                continue
            b = n["body"]

            def back(m):
                return re.sub(r" │(?= |$)", " ·", m.group(), flags=re.M)
            nb = re.sub(r"〔[^〔〕]*〕", back, b)
            fixed += b.count("│") - nb.count("│")
            n["body"] = nb
        if not fixed:
            print("멈춤: 이미 적용되었음")
            return
        print("별지 표 줄의 칸 가름 「 │ 」 %d개를 「 · 」로 되돌림" % fixed)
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
        return
    before_total = sum(count(n.get(f)) for n in nodes for f in FIELDS)
    rows, held_all, kept_status = [], [], []
    for n in nodes:
        for f in FIELDS:
            s = n.get(f)
            if not count(s):
                continue
            if f == "body" and n.get("status") in HOLD_STATUS:
                kept_status.append((label(n), n.get("status"), count(s),
                                    [l.strip() for l in s.split("\n") if count(l)]))
                continue
            if f == "title" and n.get("id") == "reg01-anx-별표-16":
                held_all.append((label(n), f, "현행 원문 제목", s))
                continue
            log, held = [], []
            new = convert(s, n.get("id"), log, held)
            for why, txt in held:
                held_all.append((label(n), f, why, txt))
            for kind, a, b in log:
                if kind.startswith("표 칸 가름"):
                    held_all.append((label(n), f, "서식 표 칸 가름 기호 %d개(annexdoc 가름표)" % b, a))
            if new != s:
                n[f] = new
                for kind, a, b in log:
                    if not kind.startswith("표 칸 가름"):
                        rows.append((label(n), f, kind, a, b))
    after_total = sum(count(n.get(f)) for n in nodes for f in FIELDS)

    # 고친 것 밖은 그대로인지 확인
    doc2 = json.loads(raw)
    for a, b in zip(nodes_of(doc2["next"][0]["tree"]), nodes):
        for k in set(a) | set(b):
            if k == "children":
                assert len(a.get(k) or []) == len(b.get(k) or []), (b.get("id"), k)
            elif k not in FIELDS:
                assert a.get(k) == b.get(k), (b.get("id"), k)
            elif a.get(k) != b.get(k):
                assert count(a[k]) > count(b[k]), (b.get("id"), k)
    for k in doc:
        if k != "next":
            assert doc[k] == doc2[k]
    assert doc["next"][1:] == doc2["next"][1:]

    kinds = {}
    for r in rows:
        kinds[r[2]] = kinds.get(r[2], 0) + 1
    print("바꾼 곳 %d (%s)" % (len(rows), ", ".join("%s %d" % kv for kv in sorted(kinds.items()))))
    print("가운데점 %d개 가 %d개 로" % (before_total, after_total))
    print("남긴 것(원문, 애매) %d곳, 유지와 이동 조 본문 %d조 %d개" % (
        len(held_all), len(kept_status), sum(k[2] for k in kept_status)))
    if not report and not write:
        for r in rows:
            print("  %s %s [%s] %s  =>  %s" % (r[0], r[1], r[2], r[3].replace("\n", "⏎")[:90], r[4].replace("\n", "⏎")[:90]))
        for h in held_all:
            print("  남김 %s %s [%s] %s" % h)
        for k in kept_status:
            print("  남김 %s [%s] %d개 %s" % (k[0], k[1], k[2], " / ".join(k[3])[:200]))

    if report:
        L = ["# 개정안 버전 2 가운데점 정리 대응표", "",
             "- 만든 스크립트: `scripts/draft2025_rev2_middot.py`",
             "- 범위: `data/draft2025.json` 의 `next[0]` 의 본문(body), 제목(title), 개정 사유(reason)",
             "- 가운데점 수: 적용 전 %d개, 적용 뒤 %d개(남긴 것만 남음)" % (before_total, after_total), "",
             "## 1. 바꾼 곳", "", "| 위치 | 칸 | 유형 | 원문 구절 | 바뀐 구절 |", "|---|---|---|---|---|"]
        esc = lambda t: t.replace("|", "\\|").replace("\n", "<br>")
        for r in rows:
            L.append("| %s | %s | %s | %s | %s |" % (r[0], r[1], r[2], esc(r[3]), esc(r[4])))
        L += ["", "## 2. 남긴 곳(원문 표기, 원문 인용, 애매한 것)", "", "| 위치 | 칸 | 까닭 | 구절 |", "|---|---|---|---|"]
        for h in held_all:
            L.append("| %s | %s | %s | %s |" % (h[0], h[1], h[2], esc(h[3])))
        L += ["", "## 3. 남긴 곳(상태 유지, 이동 조의 본문)", "",
              "현행 고시 글을 그대로 옮긴 조여서 본문을 고치면 상태와 어긋남. 고치려면 상태를 「수정」이나 「이동·수정」으로 바꾸고 사유를 함께 고쳐야 하므로 사용자 판단으로 남김.", "",
              "| 위치 | 상태 | 개수 | 가운데점이 든 줄 |", "|---|---|---|---|"]
        for k in kept_status:
            L.append("| %s | %s | %d | %s |" % (k[0], k[1], k[2], esc(" / ".join(k[3]))))
        io.open(report, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
        print("대응표:", report)

    if write:
        st = subprocess.run(["git", "status", "--porcelain", "data/draft2025.json"],
                            cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if st:
            print("멈춤: data/draft2025.json 에 커밋 전 변경이 있음 —", st)
            sys.exit(1)
        io.open(PATH, "w", encoding="utf-8", newline="\n").write(json.dumps(doc, ensure_ascii=False))
        print("적었음:", PATH)
    elif not report:
        print("(보기만 함. --write 로 적용)")


if __name__ == "__main__":
    main()
