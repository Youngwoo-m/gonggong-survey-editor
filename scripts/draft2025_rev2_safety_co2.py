# -*- coding: utf-8 -*-
r"""밀폐공간 혼합가스농도측정기에 이산화탄소 측정을 의무로 더한다 (2026. 12. 11.).

  제234조제9호의 적정공기와 별표 51은 이산화탄소 농도(1.5% 미만)를 보나, 제242조제6항의 측정기는
  산소, 황화수소, 일산화탄소, 가연성가스만 재게 되어 있어 적정공기를 확인할 수 없었음.
  「산업안전보건기준에 관한 규칙」 제618조제3호, 제619조의2제1항.
  아울러 별표 51부터 54까지의 개정 사유 머리글(현행의 문제, 관련 근거, 개정 사유)에 남은
  「그대로 이동함」 문구를 지금 고친 내용에 맞춤.

  python scripts\draft2025_rev2_safety_co2.py            보기만
  python scripts\draft2025_rev2_safety_co2.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, re, sys, zipfile

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
WRITE = "--write" in sys.argv
D = " (2026. 12. 11.)."
R = "「산업안전보건기준에 관한 규칙」"
OLDP = "* 이 서식 자체에는 지적된 것이 없음."
OLDG = "* 현행 별표/별지를 그대로 둔다 — 따로 든 근거 없음."
OLDM = "* 서식을 고치지 아니하고 그대로 이동함."
NEWP = "* 서식의 용어와 문구가 개정안 본문 및 " + R + "과 맞지 아니함."
NEWG = "* " + R + " 제618조부터 제625조까지와 별표 18, 개정안 제234조."
NEWM = "* 서식을 옮기면서 용어와 문구를 개정안 본문과 상위법에 맞춤."

FIX = [
    ("a196", "body",
     "산소농도, 황화수소농도, 일산화탄소농도 및 가연성가스(메테인) 측정이 모두 가능한",
     "산소농도, 황화수소농도, 일산화탄소농도, 이산화탄소농도 및 가연성가스(메테인) 측정이 모두 가능한"),
    ("a196", "reason",
     "제8항에 안전대, 구명밧줄과 대피용 기구(제624조, 제625조)를 더함 (2026. 12. 10.).",
     "제8항에 안전대, 구명밧줄과 대피용 기구(제624조, 제625조)를 더함 (2026. 12. 10.).\n"
     "* 제6항의 혼합가스농도측정기에 이산화탄소농도 측정을 더함. 제234조제9호의 적정공기(" + R
     + " 제618조제3호)는 이산화탄소 1.5% 미만을 요건으로 하므로, 이산화탄소를 재지 못하면 적정공기를 확인할 수 없음" + D),
    ("reg01-anx-별표-32", "reason",
     "작업장소를 맨홀, 관로와 암거, 탱크와 피트로 넓히고(제241조제2항)",
     "작업장소를 맨홀, 암거, 피트, 우물과 수직갱으로 넓히고(제241조제2항, " + R + " 별표 18)"),
    ("reg01-anx-별표-32", "reason",
     "서식 머리의 별표 번호를 현행 번호(별표 32)에서 새 번호(별표 51)로 맞춤 (2026. 12. 10.).",
     "서식 머리의 별표 번호를 현행 번호(별표 32)에서 새 번호(별표 51)로 맞춤 (2026. 12. 10.).\n"
     "* 안전장비 구비 여부의 「유해가스(4-gas) 농도측정기」를 제242조제6항에 맞추어 「혼합가스농도측정기(이산화탄소 포함)」로 고침" + D),
    ("reg01-anx-별표-34", "reason",
     "서식 머리의 별표 번호를 현행 번호(별표 34)에서 새 번호(별표 53)로 맞춤 (2026. 12. 10.).",
     "서식 머리의 별표 번호를 현행 번호(별표 34)에서 새 번호(별표 53)로 맞춤 (2026. 12. 10.).\n"
     "* 혼합가스농도측정기의 사용용도에 제242조제6항과 같이 이산화탄소농도 측정을 더함" + D),
]
for k in ("32", "33", "34", "35"):
    nid = "reg01-anx-별표-" + k
    FIX += [(nid, "reason", OLDP, NEWP), (nid, "reason", OLDG, NEWG)]
    if k != "32":
        FIX.append((nid, "reason", OLDM, NEWM))

FORM51 = ("  □ 유해가스(4-gas) 농도측정기", "  □ 혼합가스농도측정기(이산화탄소 포함)")
CO = "일산화탄소농도 측정"
CO2 = "이산화탄소농도 측정"


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def rewrite(no, fn):
    p = os.path.join(ROOT, "data/annex/gen/work2/별표%s.hwpx" % no)
    zin = zipfile.ZipFile(p)
    items = [(i, zin.read(i.filename)) for i in zin.infolist()]
    zin.close()
    with zipfile.ZipFile(p, "w") as zo:
        for info, data in items:
            data = fn(info.filename, data)
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)


def prv(data, old, new):
    for enc in ("utf-16-le", "utf-8"):
        try:
            t = data.decode(enc)
        except UnicodeDecodeError:
            continue
        return t.replace(old, new).encode(enc)
    return data


def f51(name, data):
    if name == "Contents/section0.xml":
        s = data.decode("utf-8")
        to = "<hp:t>%s</hp:t>" % FORM51[0]
        i = s.index(to)
        ps, pe = s.rindex("<hp:p ", 0, i), s.index("</hp:p>", i)
        para = re.sub(r"<hp:linesegarray>.*?</hp:linesegarray>", "", s[ps:pe].replace(to, "<hp:t>%s</hp:t>" % FORM51[1]), flags=re.S)
        return (s[:ps] + para + s[pe:]).encode("utf-8")
    if name == "Preview/PrvText.txt":
        return prv(data, FORM51[0].strip(), FORM51[1].strip())
    return data


def f53(name, data):
    if name == "Contents/section0.xml":
        s = data.decode("utf-8")
        to = "<hp:t>%s</hp:t>" % CO
        i = s.index(to)
        ps, pe = s.rindex("<hp:p ", 0, i), s.index("</hp:p>", i) + len("</hp:p>")
        para = re.sub(r"<hp:linesegarray>.*?</hp:linesegarray>", "", s[ps:pe], flags=re.S)
        clone = para.replace(to, "<hp:t>%s</hp:t>" % CO2)
        return (s[:ps] + para + clone + s[pe:]).encode("utf-8")
    if name == "Preview/PrvText.txt":
        return prv(data, CO, CO + "\r\n" + CO2)
    return data


def sec(no):
    return zipfile.ZipFile(os.path.join(ROOT, "data/annex/gen/work2/별표%s.hwpx" % no)).read("Contents/section0.xml").decode("utf-8")


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    by = {n["id"]: n for n in walk(doc["next"][0]["tree"])}
    todo = 0
    for nid, key, old, new in FIX:
        s = by[nid].get(key) or ""
        if new in s and old not in s:
            continue
        assert s.count(old) == 1, (nid, old[:30], s.count(old))
        by[nid][key] = s.replace(old, new)
        todo += 1
        print("%-18s %-6s %s" % (nid, key, new.splitlines()[-1][:90]))
    s51, s53 = sec("51"), sec("53")
    do51 = s51.count("<hp:t>%s</hp:t>" % FORM51[0]) == 1
    do53 = ("<hp:t>%s</hp:t>" % CO2) not in s53
    assert do51 or ("<hp:t>%s</hp:t>" % FORM51[1]) in s51
    assert s53.count("<hp:t>%s</hp:t>" % CO) == 1
    if do51:
        todo += 1; print("별표51  " + FORM51[1].strip())
    if do53:
        todo += 1; print("별표53  " + CO2 + " 문단 더함")
    if todo == 0:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if not WRITE:
        print("\n%d곳. 적용하려면 --write 를 붙이십시오." % todo)
        return
    if do51:
        rewrite("51", f51)
    if do53:
        rewrite("53", f53)
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n%d곳 적용함." % todo)


if __name__ == "__main__":
    main()
