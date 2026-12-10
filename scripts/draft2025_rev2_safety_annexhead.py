# -*- coding: utf-8 -*-
r"""개정안 2판 별표 51부터 54까지 서식 머리의 별표 번호를 새 번호로 맞춘다 (2026. 12. 10.).

  현행 별표 32부터 35까지를 옮긴 서식의 머리 「[ 별표 32 ]」 등을 「[ 별표 51 ]」 등으로 바꿈.
  별표 51은 이미 data/annex/gen/work2/별표51.hwpx 에 있으므로 그 파일을 고치고,
  별표 52부터 54까지는 원본을 복사하여 data/annex/gen/work2/별표5N.hwpx 를 짓고 annexRef 를 돌림.
  원본 파일과 현행(reg01) 자료는 고치지 아니함. PDF 는 hancom_worker.py 로 따로 뽑음.

  python scripts\draft2025_rev2_safety_annexhead.py            보기만
  python scripts\draft2025_rev2_safety_annexhead.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, re, sys, zipfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "data", "draft2025.json")
WRITE = "--write" in sys.argv
D = " (2026. 12. 10.)."
GEN = "data/annex/gen/work2/별표%s.hwpx"
ITEMS = [  # node id, 현행 번호, 새 번호
    ("reg01-anx-별표-32", "32", "51"),
    ("reg01-anx-별표-33", "33", "52"),
    ("reg01-anx-별표-34", "34", "53"),
    ("reg01-anx-별표-35", "35", "54"),
]
LINE = "* 서식 머리의 별표 번호를 현행 번호(별표 %s)에서 새 번호(별표 %s)로 맞춤" + D


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def rewrite(src, dst, old, new):
    zin = zipfile.ZipFile(os.path.join(ROOT, src))
    items = [(i, zin.read(i.filename)) for i in zin.infolist()]
    zin.close()
    out = []
    for info, data in items:
        if info.filename == "Contents/section0.xml":
            s = data.decode("utf-8")
            to, tn = "<hp:t>[ 별표 %s ]</hp:t>" % old, "<hp:t>[ 별표 %s ]</hp:t>" % new
            assert s.count(to) == 1, (src, s.count(to))
            i = s.index(to)
            ps, pe = s.rindex("<hp:p ", 0, i), s.index("</hp:p>", i)
            para = re.sub(r"<hp:linesegarray>.*?</hp:linesegarray>", "", s[ps:pe].replace(to, tn), flags=re.S)
            data = (s[:ps] + para + s[pe:]).encode("utf-8")
        elif info.filename == "Preview/PrvText.txt":
            for enc in ("utf-16-le", "utf-8"):
                try:
                    t = data.decode(enc)
                except UnicodeDecodeError:
                    continue
                data = t.replace("[ 별표 %s ]" % old, "[ 별표 %s ]" % new).encode(enc)
                break
        out.append((info, data))
    with zipfile.ZipFile(os.path.join(ROOT, dst), "w") as zo:
        for info, data in out:
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)


def has_head(path, no):
    p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        return False
    return ("<hp:t>[ 별표 %s ]</hp:t>" % no) in zipfile.ZipFile(p).read("Contents/section0.xml").decode("utf-8")


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    by = {n["id"]: n for n in walk(doc["next"][0]["tree"])}
    jobs, todo = [], 0
    for nid, old, new in ITEMS:
        n = by[nid]
        ar = n["annexRef"]
        assert ar["no"] == new, (nid, ar["no"])
        dst = GEN % new
        if not has_head(dst, new):
            jobs.append((ar["hwpx"], dst, old, new))
            todo += 1
            print("%s  [ 별표 %s ] → [ 별표 %s ]  %s" % (nid, old, new, dst))
        if ar["hwpx"] != dst:
            ar["hwpx"], ar["pdf"] = dst, dst[:-5] + ".pdf"
            ar["src"] = "현행 별표 %s 원본에서 머리 번호만 고침 (2026. 12. 10.)" % old
            todo += 1
        line = LINE % (old, new)
        if line not in (n.get("reason") or ""):
            n["reason"] = (n.get("reason") or "").rstrip("\n") + "\n" + line
            todo += 1
    if todo == 0:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if not WRITE:
        print("\n%d곳. 적용하려면 --write 를 붙이십시오." % todo)
        return
    for src, dst, old, new in jobs:
        rewrite(src, dst, old, new)
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n%d곳 적용함. PDF 는 hancom_worker.py --pdf 로 뽑으십시오." % todo)


if __name__ == "__main__":
    main()
