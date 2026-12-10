# -*- coding: utf-8 -*-
r"""개정안 2판(next[0]) 별표 51의 이름에서 「지하시설물」을 뺀다 (2026. 12. 10.).

  제241조제2항과 제242조가 밀폐공간 조문을 지하시설물측량 밖의 작업에도 적용하므로, 현행 별표 32를
  옮긴 별표 51 「지하시설물 밀폐공간 작업허가서」를 「밀폐공간 작업허가서」로 바꿈.
  1. 별표 51 노드의 이름, 처리(이동 → 이동ㆍ수정), 개정 사유
  2. 제242조제1항제2호의 서식 이름과 개정 사유
  3. 서식 파일: 현행 원본 HWPX 를 복사하여 제목 글만 바꾼 data/annex/gen/work2/별표51.hwpx 를 짓고
     annexRef 의 hwpx 와 pdf 를 그 파일로 돌림 (PDF 는 hancom_worker.py 로 따로 뽑음)
     서식 머리의 「[ 별표 32 ]」 표시는 별표 52부터 54까지와 같이 원본대로 둠.

  python scripts\draft2025_rev2_annex51_name.py            보기만
  python scripts\draft2025_rev2_annex51_name.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, re, sys, zipfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "data", "draft2025.json")
ORIG = "data/annex/원본/work/[별표 32] 지하시설물 밀폐공간 작업허가서.hwpx"
GEN_HWPX = "data/annex/gen/work2/별표51.hwpx"
GEN_PDF = "data/annex/gen/work2/별표51.pdf"
WRITE = "--write" in sys.argv
OLD, NEW = "지하시설물 밀폐공간 작업허가서", "밀폐공간 작업허가서"
D = " (2026. 12. 10.)."
MID = "·"   # 처리 표시는 다른 노드와 같은 가운데점을 씀 ('이동·수정')

FIX = [
    ("a196", "body",
     "별표 51에 따른 지하시설물 밀폐공간 작업허가서를",
     "별표 51에 따른 밀폐공간 작업허가서를"),
    ("a196", "reason",
     "별표 52 안전작업 배치도는 도로에 있는 맨홀 등에서 작업하는 경우에 따르게 함 (2026. 12. 10.).",
     "별표 52 안전작업 배치도는 도로에 있는 맨홀 등에서 작업하는 경우에 따르게 함 (2026. 12. 10.).\n"
     "* 별표 51의 이름이 「밀폐공간 작업허가서」로 바뀌었으므로 제1항제2호의 서식 이름을 맞춤" + D),
    ("reg01-anx-별표-32", "title", OLD, NEW),
    ("reg01-anx-별표-32", "reason",
     "* 서식을 고치지 아니하고 그대로 이동함.",
     "* 제241조제2항과 제242조가 밀폐공간 조문을 지하시설물측량 밖의 작업에도 적용하므로, 서식 이름에서 「지하시설물」을 뺌. 서식의 칸과 내용은 고치지 아니함" + D),
    ("reg01-anx-별표-32", "reason",
     "* 서식과 내용은 현행의 것을 그대로 씀.",
     "* 서식 이름을 「밀폐공간 작업허가서」로 바꾸고, 칸과 내용은 현행의 것을 그대로 씀."),
]


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def build_hwpx():
    """원본 HWPX 의 제목 글만 바꾸고, 고친 문단의 줄 배치 정보를 지우고, 미리보기 글을 갱신함"""
    src = os.path.join(ROOT, ORIG)
    dst = os.path.join(ROOT, GEN_HWPX)
    zin = zipfile.ZipFile(src)
    items = [(i, zin.read(i.filename)) for i in zin.infolist()]
    out = []
    for info, data in items:
        if info.filename == "Contents/section0.xml":
            s = data.decode("utf-8")
            tag = "<hp:t>%s</hp:t>" % OLD
            assert s.count(tag) == 1
            i = s.index(tag)
            ps = s.rindex("<hp:p ", 0, i)
            pe = s.index("</hp:p>", i)
            para = s[ps:pe]
            para = para.replace(tag, "<hp:t>%s</hp:t>" % NEW)
            para = re.sub(r"<hp:linesegarray>.*?</hp:linesegarray>", "", para, flags=re.S)
            s = s[:ps] + para + s[pe:]
            data = s.encode("utf-8")
        elif info.filename == "Preview/PrvText.txt":
            for enc in ("utf-16-le", "utf-8"):
                try:
                    t = data.decode(enc)
                except UnicodeDecodeError:
                    continue
                if OLD in t:
                    data = t.replace(OLD, NEW).encode(enc)
                    break
        out.append((info, data))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with zipfile.ZipFile(dst, "w") as zo:
        for info, data in out:
            ct = zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = ct
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)
    print("지음:", GEN_HWPX)


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    by = {n["id"]: n for n in walk(doc["next"][0]["tree"])}
    an = by["reg01-anx-별표-32"]
    assert an["annexRef"]["no"] == "51" and by["a196"]["no"] == 242
    todo = 0
    for nid, key, old, new in FIX:
        s = by[nid][key]
        if new in s and (old not in s or old in new):
            continue
        assert s.count(old) == 1, (nid, key, s.count(old))
        by[nid][key] = s.replace(old, new)
        todo += 1
        print("%-18s %-6s → %s" % (nid, key, new[:80]))
    st = "이동" + MID + "수정"
    if an["status"] != st:
        assert an["status"] == "이동"
        an["status"] = st
        todo += 1
        print("reg01-anx-별표-32  status → " + st)
    ar = an["annexRef"]
    if ar.get("hwpx") != GEN_HWPX:
        ar["hwpx"], ar["pdf"] = GEN_HWPX, GEN_PDF
        ar["src"] = "현행 별표 32 원본에서 이름만 고침 (2026. 12. 10.)"
        todo += 1
        print("reg01-anx-별표-32  annexRef → " + GEN_HWPX)
    if todo == 0:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if not WRITE:
        print("\n%d곳. 적용하려면 --write 를 붙이십시오." % todo)
        return
    build_hwpx()
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n%d곳 적용함. PDF 는 hancom_worker.py --pdf 로 뽑으십시오." % todo)


if __name__ == "__main__":
    main()
