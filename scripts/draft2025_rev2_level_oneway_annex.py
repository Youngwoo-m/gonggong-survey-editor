# -*- coding: utf-8 -*-
r"""개정안 2판에 3급과 4급 편도관측 허용(연구진 최종안, 2026. 12.)의 별표와 부칙을 담는다 (2026. 12. 13.).

  1. 별표 3(현행 별표 7, 공공수준점측량 정확도 관리표) 서식에 관측방식(왕복관측, 편도관측) 기재란을 신설함
       - 1급에서 3급 서식(첫 쪽)은 머리 표 둘째 줄의 빈 칸에,
         4급 서식(둘째 쪽)은 맨 아래 줄 「비고」 오른쪽 빈 칸에 적음
       - 현행 원본 HWPX 를 data/annex/gen/work2/별표3.hwpx 로 복사하여 고침(머리 번호도 별표 3으로)
       - 개정안 자료의 노드 reg01-anx-별표-7 을 이동에서 이동ㆍ수정으로 바꾸고 서식 길을 새 파일로 바꿈
  2. 부칙 신설 -- 개정안 자료의 맨 끝(삭제 앞)에 「부칙」 편을 세움(부록과 같은 isAppendix 꼴)

  먼저 draft2025_rev2_level_oneway.py 를 적용한 뒤 실행함. PDF 는 hancom_worker.py --pdf 로 따로 뽑음.

  python scripts\draft2025_rev2_level_oneway_annex.py          보기만
  python scripts\draft2025_rev2_level_oneway_annex.py --write  적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, re, sys, zipfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "data", "draft2025.json")
ORIG = os.path.join(ROOT, "data", "annex", "원본", "work", "[별표 7] 공공수준점측량 정확도 관리표.hwpx")
GEN = os.path.join(ROOT, "data", "annex", "gen", "work2", "별표3.hwpx")
WRITE = "--write" in sys.argv
NL = chr(10)
FIELD = "관측방식 :<hp:lineBreak/>□ 왕복관측  □ 편도관측"
FIELD4 = "관측방식 :<hp:lineBreak/>□ 왕복관측<hp:lineBreak/>□ 편도관측"
SUPPL = "이 고시는 발령한 날부터 시행한다. 다만, 이 고시 시행 전에 작업계획서를 제출한 공공측량은 종전의 규정에 따른다."


def set_cell(s, tc_start, text):
    """tc_start 에서 시작하는 칸의 빈 run 에 글을 넣는다(줄 배치 정보는 지움)."""
    e = s.index("</hp:tc>", tc_start)
    cell = s[tc_start:e]
    runs = re.findall(r'<hp:run charPrIDRef="\d+"/>', cell)
    assert len(runs) == 1, "빈 칸이 아님"
    cid = re.search(r'charPrIDRef="(\d+)"', runs[0]).group(1)
    cell = cell.replace(runs[0], '<hp:run charPrIDRef="%s"><hp:t>%s</hp:t></hp:run>' % (cid, text))
    cell = re.sub(r"<hp:linesegarray>.*?</hp:linesegarray>", "", cell, flags=re.S)
    return s[:tc_start] + cell + s[e:]


def edit0(s):
    # 제목 줄 머리 번호
    old = "<hp:t>[ 별표 7 ]</hp:t>"
    assert s.count(old) == 1
    s = s.replace(old, "<hp:t>[ 별표 3 ]</hp:t>")
    # 머리 표 둘째 줄의 마지막 빈 칸(colAddr 20, rowAddr 1)
    m = re.search(r'<hp:cellAddr colAddr="20" rowAddr="1"/>', s)
    assert m
    tc = s.rindex("<hp:tc ", 0, m.start())
    return set_cell(s, tc, FIELD)


def edit1(s):
    # 4급 서식 맨 아래 줄 「비고」 칸 바로 다음 칸
    i = s.index("<hp:t>비고</hp:t>")
    nxt = s.index("<hp:tc ", i)
    return set_cell(s, nxt, FIELD4)


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    tree = doc["next"][0]["tree"]
    by = {n["id"]: n for n in walk(tree)}
    an = by["reg01-anx-별표-7"]
    if an["status"] != "이동" and "이동" in an["status"] and "수정" in an["status"]:
        raise SystemExit("이미 적용되어 있습니다 -- 멈춥니다.")
    assert an["annexRef"]["no"] == "3"
    assert not any(t.get("title") == "부칙" for t in tree)
    # 새 서식 파일
    zin = zipfile.ZipFile(ORIG)
    items = [(i, zin.read(i.filename)) for i in zin.infolist()]
    zin.close()
    out = []
    for info, data in items:
        if info.filename == "Contents/section0.xml":
            data = edit0(data.decode("utf-8")).encode("utf-8")
        elif info.filename == "Contents/section1.xml":
            data = edit1(data.decode("utf-8")).encode("utf-8")
        elif info.filename == "Preview/PrvText.txt":
            for enc in ("utf-16-le", "utf-8"):
                try:
                    t = data.decode(enc).replace("[ 별표 7 ]", "[ 별표 3 ]")
                    data = t.encode(enc)
                    break
                except UnicodeDecodeError:
                    continue
        out.append((info, data))
    print("서식  별표 3 머리 번호, 1~3급 서식 둘째 줄 끝 칸, 4급 서식 비고 옆 칸에 「%s」" % FIELD)

    # 개정안 자료
    ref = an["annexRef"]
    ref["hwpx"] = "data/annex/gen/work2/별표3.hwpx"
    ref["pdf"] = "data/annex/gen/work2/별표3.pdf"
    ref["src"] = "현행 별표 7 원본에 관측방식 기재란을 더함 (2026. 12. 13.)"
    ref.pop("previewDir", None)
    an["status"] = "이동·수정"
    old1 = "* 서식을 고치지 아니하고 그대로 이동함."
    old2 = "* 서식과 내용은 현행의 것을 그대로 씀."
    assert an["reason"].count(old1) == 1 and an["reason"].count(old2) == 1
    an["reason"] = an["reason"].replace(
        old1, "* 3급과 4급 공공수준점측량의 편도관측 허용(제51조제2항제1호나목 단서)에 맞추어 관측방식을 적도록 함.")
    an["reason"] = an["reason"].replace(
        old2, "* 1급에서 3급 서식 머리 표 둘째 줄 끝 칸과 4급 서식 맨 아래 줄 「비고」 옆 칸에 「관측방식 : □ 왕복관측  □ 편도관측」을 신설함. 그 밖의 칸과 내용은 현행의 것을 그대로 씀 (2026. 12. 13.).")
    supp = {
        "id": "suppl-group", "level": "편", "no": 9, "branch": 0, "title": "부칙", "body": "",
        "status": "신설", "legacyNo": "", "reason": "", "sourceRef": None, "history": [],
        "children": [{
            "id": "suppl-1", "level": "조", "no": 0, "branch": 0, "title": "부칙", "body": SUPPL,
            "status": "신설", "legacyNo": "",
            "reason": "[변경 사유]" + NL + NL + "○ 개정 사유:" + NL + NL
                      + "* 3급과 4급 공공수준점측량의 편도관측 허용으로 관측방법이 달라지므로, 시행 전에 작업계획서를 제출한 공공측량에는 종전의 규정을 적용하여 작업 중인 측량의 혼선을 막음." + NL + NL
                      + "○ 개정 내용:" + NL + NL
                      + "* 시행일은 발령한 날로 하고, 시행 전에 작업계획서를 제출한 공공측량은 종전의 규정에 따르도록 함(연구진 최종안, 2026. 12.)." + NL
                      + "* 이 개정안의 다른 개정 사항의 시행일과 경과조치는 따로 정하지 아니하였음. 협의 결과에 따라 부칙을 합쳐 정비함.",
            "sourceRef": None, "history": [], "children": [], "collapsed": True, "isAppendix": True}],
        "collapsed": False, "isAppendix": True}
    i = next(k for k, t in enumerate(tree) if t.get("id") == "del-group")
    tree.insert(i, supp)
    print("부칙 편 신설 (삭제 앞), 별표 3 노드 이동·수정")
    if not WRITE:
        print("보기만 함. 적용하려면 --write")
        return
    os.makedirs(os.path.dirname(GEN), exist_ok=True)
    with zipfile.ZipFile(GEN, "w") as zo:
        for info, data in out:
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("적용함. PDF 는 hancom_worker.py --pdf 로 뽑고 annexRef.pages 를 확인하십시오.")


if __name__ == "__main__":
    main()
