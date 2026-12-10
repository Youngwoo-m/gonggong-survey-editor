# -*- coding: utf-8 -*-
r"""개정안 2판 별표 51(밀폐공간 작업허가서) 서식 안의 칸을 개정안과 상위법에 맞춘다 (2026. 12. 10.).

  draft2025_rev2_annex51_name.py 가 지은 data/annex/gen/work2/별표51.hwpx 를 고침.
  1. 작업장소: 상수맨홀, 하수맨홀 → 맨홀, 관로와 암거, 탱크와 피트 (제241조제2항, 지하시설물측량 밖에도 적용)
  2. 서명란: 작업감시인 → 감시인 (제234조제5호), 머리의 가운데점은 「-」로
  3. 산소농도: 18∼21% → 18% 이상 23.5% 미만 (「산업안전보건기준에 관한 규칙」 제618조제3호 적정공기)
  4. 탄산가스 → 이산화탄소 (같은 규칙 제618조, 개정안 제234조)
  5. 하수도 작업은 계속환기 → 작업 중에도 계속 환기 (같은 규칙 제620조제1항)
  6. 담당공무원 → 승인자 (제242조제1항제2호의 보고 및 승인)
  고친 문단의 줄 배치 정보를 지우고 미리보기 글을 갱신함. PDF 는 hancom_worker.py 로 따로 뽑음.

  python scripts\draft2025_rev2_annex51_form.py            보기만
  python scripts\draft2025_rev2_annex51_form.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, re, sys, zipfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "data", "draft2025.json")
HWPX = os.path.join(ROOT, "data", "annex", "gen", "work2", "별표51.hwpx")
WRITE = "--write" in sys.argv
D = " (2026. 12. 10.)."
DOT = "ㆍ"   # 원본 서식의 머리표(ㆍ)

TEXT = [
    (" 2. 작업장소 :  □ 상수맨홀  □ 하수맨홀  □ 기타 (                       )",
     " 2. 작업장소 :  □ 맨홀  □ 관로, 암거  □ 탱크, 피트  □ 기타 (               )"),
    ("  " + DOT + " 안전관리책임자명 :", "  - 안전관리책임자명 :"),
    ("  " + DOT + " 작업자명 :", "  - 작업자명 :"),
    ("  " + DOT + " 작업감시인 :", "  - 감시인 :"),
    ("□ 18% 미만(    ) ", "□ 18% 미만, 23.5% 이상(  ) "),
    ("  □ 18∼21%(     )", "  □ 18∼23.5%(     )"),
    ("탄산가스(CO", "이산화탄소(CO"),
    ("※ 하수도 작업은 계속환기 실시", "※ 작업 중에도 계속 환기 실시"),
    ("담당공무원", "승인자"),
]

REASON = ("* 서식을 고치지 아니하고 그대로 이동함.",)
REASON_ADD = ("* 서식 안의 칸을 개정안과 상위법에 맞춤. 작업장소를 맨홀, 관로와 암거, 탱크와 피트로 넓히고(제241조제2항), "
              "작업감시인을 감시인으로(제234조제5호), 산소농도의 적정 범위를 18% 이상 23.5% 미만으로(「산업안전보건기준에 관한 규칙」 제618조제3호), "
              "탄산가스를 이산화탄소로, 하수도 작업에 한정한 계속 환기를 모든 작업으로(같은 규칙 제620조제1항), "
              "담당공무원을 제242조제1항제2호의 승인자로 고침" + D)


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def edit_xml(s):
    todo = 0
    for old, new in TEXT:
        to, tn = "<hp:t>%s</hp:t>" % old, "<hp:t>%s</hp:t>" % new
        if old != new and s.count(to) == 0 and s.count(tn) == 1:
            continue
        # 한 덩이 글이 아니라 문단 안 일부인 경우(머리표)도 처리
        if s.count(to) == 1:
            i = s.index(to)
            ps, pe = s.rindex("<hp:p ", 0, i), s.index("</hp:p>", i)
            para = s[ps:pe].replace(to, tn)
        else:
            k = s.count(">" + old)
            if k == 0 and (">" + new) in s:
                continue
            assert k == 1, (old, k)
            i = s.index(">" + old)
            ps, pe = s.rindex("<hp:p ", 0, i), s.index("</hp:p>", i)
            if (">" + new) in s[ps:pe]:
                continue
            para = s[ps:pe].replace(">" + old, ">" + new, 1)
        para = re.sub(r"<hp:linesegarray>.*?</hp:linesegarray>", "", para, flags=re.S)
        s = s[:ps] + para + s[pe:]
        todo += 1
        print("서식  %s\n  → %s" % (old.strip(), new.strip()))
    return s, todo


def edit_prv(t):
    for old, new in TEXT:
        t = t.replace(old.strip(), new.strip())
    return t


def main():
    zin = zipfile.ZipFile(HWPX)
    items = [(i, zin.read(i.filename)) for i in zin.infolist()]
    zin.close()
    out, todo = [], 0
    for info, data in items:
        if info.filename == "Contents/section0.xml":
            s, n = edit_xml(data.decode("utf-8"))
            todo += n
            data = s.encode("utf-8")
        elif info.filename == "Preview/PrvText.txt":
            for enc in ("utf-16-le", "utf-8"):
                try:
                    data = edit_prv(data.decode(enc)).encode(enc)
                    break
                except UnicodeDecodeError:
                    continue
        out.append((info, data))

    doc = json.load(io.open(SRC, encoding="utf-8"))
    by = {n["id"]: n for n in walk(doc["next"][0]["tree"])}
    an = by["reg01-anx-별표-32"]
    assert an["annexRef"]["no"] == "51" and an["annexRef"]["hwpx"].endswith("gen/work2/별표51.hwpx")
    if REASON_ADD not in an["reason"]:
        anchor = "서식 이름에서 「지하시설물」을 뺌. 서식의 칸과 내용은 고치지 아니함" + D
        assert an["reason"].count(anchor) == 1
        an["reason"] = an["reason"].replace(anchor, "서식 이름에서 「지하시설물」을 뺌" + D + "\n" + REASON_ADD)
        old = "* 서식 이름을 「밀폐공간 작업허가서」로 바꾸고, 칸과 내용은 현행의 것을 그대로 씀."
        assert an["reason"].count(old) == 1
        an["reason"] = an["reason"].replace(old, "* 서식 이름을 「밀폐공간 작업허가서」로 바꾸고, 작업장소, 산소농도 범위, 가스 이름, 환기 안내, 서명란을 고침.")
        todo += 1
        print("reg01-anx-별표-32 reason 갱신")
    if todo == 0:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if not WRITE:
        print("\n%d곳. 적용하려면 --write 를 붙이십시오." % todo)
        return
    with zipfile.ZipFile(HWPX, "w") as zo:
        for info, data in out:
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n%d곳 적용함. PDF 는 hancom_worker.py --pdf 로 뽑으십시오." % todo)


if __name__ == "__main__":
    main()
