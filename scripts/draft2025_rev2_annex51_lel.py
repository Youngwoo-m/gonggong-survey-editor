# -*- coding: utf-8 -*-
r"""별표 51 밀폐공간 작업허가서에 가연성가스(메테인) 농도 측정결과 줄을 더한다 (2026. 12. 11.).

  기준: 「산업안전보건기준에 관한 규칙」 제296조제2호(인화성 가스가 발생할 우려가 있는 지하작업장 등에서
  가스의 농도가 인화하한계 값의 25퍼센트 이상이면 대피, 점화원 사용 중지, 통풍과 환기).
  제242조제6항이 가연성가스(메테인)를 재게 하므로 허가서에도 적을 칸을 둠.
  표 행은 황화수소 줄을 복제해 일산화탄소 줄 뒤에 넣고, 아래 행의 rowAddr 와 rowCnt, 표 높이를 맞춤.
  일산화탄소 줄의 빈 문단을 지워 늘어난 높이를 줄임.

  python scripts\draft2025_rev2_annex51_lel.py            보기만
  python scripts\draft2025_rev2_annex51_lel.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, re, sys, zipfile

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
HW = os.path.join(ROOT, "data/annex/gen/work2/별표51.hwpx")
WRITE = "--write" in sys.argv
R = "「산업안전보건기준에 관한 규칙」"
LABEL = "가연성가스(메테인) 농도 측정결과"
BAD = "□ 인화하한계 25% 이상(    )"
GOOD = "  □ 25% 미만(     )"
NID = "reg01-anx-별표-32"
OLD_R = "* 안전장비 구비 여부의 「유해가스(4-gas) 농도측정기」를 제242조제6항에 맞추어 「혼합가스농도측정기(이산화탄소 포함)」로 고침 (2026. 12. 11.)."
NEW_R = OLD_R + ("\n* 제242조제6항이 재게 하는 가연성가스(메테인)의 농도 측정결과 줄을 더하고, 기준을 " + R
                 + " 제296조제2호에 따라 인화하한계 값의 25% 미만으로 둠 (2026. 12. 11.).")
LSA = re.compile(r"<hp:linesegarray>.*?</hp:linesegarray>", re.S)


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def edit(s):
    rows = list(re.finditer(r"<hp:tr>.*?</hp:tr>", s, re.S))
    h2s = next(m for m in rows if "S) 농도 측정결과" in m.group(0))
    co = next(m for m in rows if "일산화탄소(CO) 농도 측정결과" in m.group(0))
    assert 'rowAddr="7"' in co.group(0)
    # 일산화탄소 줄: 빈 문단을 지우고 높이를 황화수소 줄과 같게
    co_new = co.group(0)
    empty = re.search(r'<hp:p [^>]*><hp:run charPrIDRef="8"><hp:t/></hp:run></hp:p>', co_new)
    co_new = co_new.replace(empty.group(0), "")
    co_new = LSA.sub("", co_new).replace('height="3325"', 'height="2048"')
    # 새 줄
    new = LSA.sub("", h2s.group(0)).replace('rowAddr="5"', 'rowAddr="8"')
    new = re.sub(r"<hp:run charPrIDRef=\"8\"><hp:t>황화수소\(H</hp:t></hp:run><hp:run charPrIDRef=\"13\"><hp:t>2</hp:t></hp:run><hp:run charPrIDRef=\"8\"><hp:t>S\) 농도 측정결과</hp:t></hp:run>",
                 '<hp:run charPrIDRef="8"><hp:t>%s</hp:t></hp:run>' % LABEL, new)
    new = new.replace("<hp:t>□ 10ppm이상(    )</hp:t>", "<hp:t>%s</hp:t>" % BAD).replace("<hp:t>  □ 10ppm미만(     )</hp:t>", "<hp:t>%s</hp:t>" % GOOD)
    assert LABEL in new and BAD in new and GOOD in new
    head, tail = s[:co.start()], s[co.end():]
    # 아래 행 번호 하나씩 밀기
    tail = re.sub(r'rowAddr="(\d+)"', lambda m: 'rowAddr="%d"' % (int(m.group(1)) + 1) if int(m.group(1)) >= 8 else m.group(0), tail)
    s = head + co_new + new + tail
    s = s.replace('rowCnt="13" colCnt="3"', 'rowCnt="14" colCnt="3"', 1)
    s = s.replace('height="67378" heightRelTo="ABSOLUTE"', 'height="%d" heightRelTo="ABSOLUTE"' % (67378 - 1277 + 2048), 1)
    return s


def main():
    z = zipfile.ZipFile(HW)
    s = z.read("Contents/section0.xml").decode("utf-8")
    z.close()
    doc = json.load(io.open(SRC, encoding="utf-8"))
    node = {n["id"]: n for n in walk(doc["next"][0]["tree"])}[NID]
    do_form = LABEL not in s
    do_json = NEW_R not in node["reason"]
    if not (do_form or do_json):
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if do_form:
        assert 'rowCnt="13"' in s and 'height="67378"' in s
        s2 = edit(s)
        print("별표51  %s | %s %s  (행 14개)" % (LABEL, BAD, GOOD.strip()))
    if do_json:
        assert node["reason"].count(OLD_R) == 1
        print(NID, NEW_R.splitlines()[-1][:90])
    if not WRITE:
        print("\n적용하려면 --write 를 붙이십시오.")
        return
    if do_form:
        zin = zipfile.ZipFile(HW)
        items = [(i, zin.read(i.filename)) for i in zin.infolist()]
        zin.close()
        with zipfile.ZipFile(HW, "w") as zo:
            for info, data in items:
                if info.filename == "Contents/section0.xml":
                    data = s2.encode("utf-8")
                elif info.filename == "Preview/PrvText.txt":
                    for enc in ("utf-16-le", "utf-8"):
                        try:
                            t = data.decode(enc)
                        except UnicodeDecodeError:
                            continue
                        k = t.find("30ppm미만")
                        if k >= 0:
                            e = t.find("\n", k)
                            e = len(t) if e < 0 else e + 1
                            t = t[:e] + "<%s><%s%s>\r\n" % (LABEL, BAD, GOOD) + t[e:]
                        data = t.encode(enc)
                        break
                zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                zi.compress_type = zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
                zi.external_attr = info.external_attr
                zo.writestr(zi, data)
    if do_json:
        node["reason"] = node["reason"].replace(OLD_R, NEW_R)
        io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("적용함.")


if __name__ == "__main__":
    main()
