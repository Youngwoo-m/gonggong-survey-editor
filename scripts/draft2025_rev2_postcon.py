# -*- coding: utf-8 -*-
r"""작업규정 개정안 2판에 응용측량의 「준공 후 측량」을 더한다.

  근거 : 07.연구진행\준공측량\준공후측량_조문초안_20261204.md 와 같은 자리의 협의자료
         (2026. 12. 4. 협의용 초안). 2026. 12. 5. 연구책임자 지시로 2판에 반영.
  자료 : data\draft2025.json 의 next[0](2판)만 고친다. 1판(본판)은 건드리지 아니한다.

  고치는 것
    ㉠ 응용측량 편 정의 조(제137조) 제1호에 「준공 후 현황 파악」을 더하고
       제5호 「준공 후 측량」을 끝에 붙인다.
    ㉡ 응용측량 편 개설 장 끝(측량표지의 형상 등 다음)에 「준공 후 측량」 조를 신설한다.
       편집기가 조 번호를 차례로 다시 매기고 가지번호를 지우므로, 협의 초안의
       제141조의2 는 제142조가 되고 뒤의 조가 하나씩 밀린다.
    ㉢ 밀린 조를 부르는 본문 인용을 defstruct.remap_body 로 옮기고,
       사유의 조 스스로의 새 번호 문형(「제N조가 됨」)만 고친다 (draft2025_rev2_road.py 와 같음).
    ㉣ 지하시설물도 작성시기 조(밀린 뒤 제205조)에 제3항을 더한다.
    ㉤ 별표 17(측량의 종류별 성과패키지의 구성)의 표를 2판 전용 개체 t4316n 으로 떠서
       「준공 후 측량(신설)」 행을 지상라이다측량(신설) 행 앞에 넣는다. 1판의 t4316 은 그대로 둔다.
    ㉥ 개설 장 사유의 조문 수와 2판 설명(note)을 맞춘다.

  python scripts\draft2025_rev2_postcon.py            보기만
  python scripts\draft2025_rev2_postcon.py --write    자료에 적는다 (이미 있으면 멈춤)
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
WRITE = "--write" in sys.argv
NEW_ID = "a-postcon-survey"
DATE = "2026-12-05"


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def find_chap(tree, pyeon_title, chap_title):
    for p in tree:
        if p.get("level") == "편" and p.get("title") == pyeon_title:
            for c in p.get("children") or []:
                if c.get("level") == "장" and c.get("title") == chap_title:
                    return p, c
    raise SystemExit("못 찾음: %s 편 %s 장" % (pyeon_title, chap_title))


# ── ㉠ 정의 조
DEF1_OLD = "계획, 조사, 설계, 용지취득 및 관리에 이용되는 측량을 말한다."
DEF1_NEW = "계획, 조사, 설계, 용지취득, 준공 후 현황 파악 및 관리에 이용되는 측량을 말한다."
DEF5 = ("5. \"준공 후 측량\"이란 건설공사를 마친 뒤 시공된 시설물과 공사로 변동된 지형지물의 "
        "위치, 형상 및 제원을 측정하여 현황을 파악하고 준공측량도면 등을 작성하는 측량을 말한다.")
DEF_REASON_ADD = """

[2판 추가 사유 (%s, 준공 후 측량)]

○ 현행의 문제:

* 응용측량의 정의가 계획, 조사, 설계, 용지취득 및 관리로 한정되어 건설공사를 마친 뒤의 현황 측량이 들어설 자리가 없음.

○ 관련 근거:

* 「공간정보의 구축 및 관리 등에 관한 법률」 제11조제3항, 같은 법 시행규칙 제7조제2항 —— 통보 대상 건설공사를 완공하면 준공측량도면을 통보함.

○ 개정 내용:

* 제1호 응용측량의 쓰임에 「준공 후 현황 파악」을 더함.
* 제5호 「준공 후 측량」을 신설함 —— 다른 규정의 「준공측량」과 범위가 겹치지 않도록 「준공 후 측량」으로 씀. 끝에 붙여 앞 호의 번호를 밀지 아니함.""" % DATE

# ── ㉡ 새 조 (인용 번호는 조 하나가 밀린 뒤의 번호로 적는다. 도로 현황측량은 제153조가 된다)
NEW_BODY = "\n".join([
    "① 응용측량 대상 시설물의 준공 후 측량은 이 편의 해당 장에서 정하는 바에 따르고, 해당 장에서 "
    "정하지 아니한 사항은 이 조에 따른다. 다만, 도로대장을 작성하거나 변경하기 위한 준공 후 측량은 "
    "제153조에 따른다.",
    "② 이 편의 각 장에서 측량 방법을 정하지 아니한 시설물과 공사로 변동된 주변 지형지물의 준공 후 "
    "측량은 제3편제2장 지상현황측량을 준용한다. 이 경우 세부측량의 정확도는 제90조 표의 축척 "
    "500분의 1 기준에 따른다.",
    "③ 준공 후 측량에는 설계 및 시공 단계에서 설치한 기준점 가운데 준공 시점까지 위치 변동이 없고 "
    "보존 상태가 양호한 기준점을 사용할 수 있다. 이 경우 점검측량으로 위치를 확인하고, 기준점이 "
    "부족하면 제2편에 따라 설치한다.",
    "④ 시공 과정에서 측량하여 검측을 마친 시설물의 위치와 속성 자료는 시행자의 승인을 받아 준공 후 "
    "측량의 성과로 사용할 수 있다. 이 경우 그 자료의 정확도 관리표를 함께 제출한다.",
    "⑤ 「공간정보의 구축 및 관리 등에 관한 법률」 제11조제3항에 따른 건설공사의 준공측량도면은 "
    "「수치지도 수정용 건설공사준공도면 작성에 관한 지침」에 따라 작성한다. 그 밖의 건설공사의 "
    "준공 후 측량으로 작성하는 도면도 이 지침을 준용할 수 있다.",
    "⑥ 시공 중 구조물의 위치를 표시하거나 확인 또는 검사하기 위한 측량은 준공 후 측량에 포함하지 "
    "아니한다.",
    "⑦ 준공 후 측량의 성과는 제17조에 따른 성과패키지로 정리하며, 성과 등의 종류는 별표 17에서 정한다.",
])

NEW_REASON = """[변경 사유]

○ 현행 규정:

* 없음 —— 신설.

○ 현행의 문제:

* 현행 작업규정과 개정안에는 건설공사를 마친 뒤의 측량을 정한 조가 도로 현황측량(제153조)뿐이며, 그 밖의 시설물은 준공 후 측량의 방법과 성과 기준이 없음.
* 「공간정보의 구축 및 관리 등에 관한 법률」 제11조제3항과 같은 법 시행규칙 제7조제2항은 공공측량시행자가 통보 대상 건설공사를 완공하면 준공측량도면을 통보하도록 정하나, 이를 작성하는 측량을 작업규정이 다루지 아니함.
* 연구진 「성과심사 미이행 규정공백 분석보고서」(2026. 12. 1. 원고)에서 사업유형 「준공측량」 168건 중 49건이 성과심사와 연결되지 아니함(보정 전 값).

○ 관련 근거:

* 「공간정보의 구축 및 관리 등에 관한 법률」 제11조제3항, 같은 법 시행령 제11조제4항 및 별표 3, 같은 법 시행규칙 제7조제2항, 제3항.
* 국토지리정보원 「수치지도 수정용 건설공사준공도면 작성에 관한 지침」(제2023-3720호).

○ 개정 사유:

* 별도 장을 두지 아니하고 노선측량처럼 각 응용측량이 설계에서 끝나지 않고 준공 후 측량까지 포함하도록 하며, 공통 사항을 이 조 한 조로 정함.
* 각 장에서 측량 방법을 정하지 아니한 시설물은 제3편제2장 지상현황측량을 준용하여 새 측량 체계를 만들지 아니함.
* 「일반측량 작업규정」은 변경하지 아니하고 이 규정에서 준용하지도 아니함.

○ 개정 내용:

* 응용측량 편 개설 장 끝에 이 조를 신설함 —— 협의 초안의 가지번호 제141조의2 는 번호를 다시 매겨 제142조가 되고 뒤의 조가 하나씩 밀림.
* 성과패키지의 구성은 별표 17에 「준공 후 측량(신설)」 행으로 더함.
* 지하시설물도를 준공측량도면의 지하시설물 현황으로 쓸 수 있게 함(제205조제3항).

○ 확정 전 확인할 것:

* 제2항 후단의 정확도 —— 연구진 제안 문장. 제90조 표의 축척 1/1,000 기준(수평위치 0.70m)은 도로대장 심사기준보다 느슨하고 준공도면 지침의 1:1,200 축척은 표에 없어 축척 1/500 기준(수평위치 0.25m, 표고점 0.25m)을 제안함.
* 제5항 후단 —— 연구진 제안 문장. 시행령 별표 3의 통보 대상에 관로 공사와 건축물이 없어 통보 대상이 아닌 건설공사도 지침을 준용할 수 있게 함.
* 공공기관이 발주한 건설공사의 준공 후 측량이 법 제2조제3호가목의 공공측량에 해당하는지 —— 연구책임자 판단 사항.
* 준공도면 지침 일부개정안(2026. 11. 16. 행정예고)의 내용과 제5항 인용의 정합."""

# ── ㉣ 지하시설물도 작성시기
A_UG_ADD = "③ 제1항과 제2항에 따라 작성한 지하시설물도는 제142조제5항에 따른 준공측량도면의 지하시설물 현황으로 사용할 수 있다."
UG_REASON_ADD = """

[2판 추가 사유 (%s, 준공 후 측량)]

○ 개정 내용:

* 제3항을 신설하여 지하시설물도를 제142조제5항에 따른 준공측량도면의 지하시설물 현황으로 쓸 수 있게 하고, 같은 시설물을 두 번 측량하지 않게 함.""" % DATE

# ── ㉤ 별표 17
ROW17 = ("준공 후 측량(신설)",
         "작업계획서 / 기준점 점검측량 성과 / 관측기록부 / 계산부 / 준공측량도면(dwg 또는 dxf) / "
         "지하시설물 현황도(해당하는 경우) / 설계 대비 차이 조서 / 시공 중 검측 자료 목록과 그 "
         "정확도 관리표(사용한 경우) / 정확도 관리표 / 품질평가표 / 메타데이터 / 그 밖의 자료",
         "없음(개정안 제142조)")
ANX_REASON_ADD = """

[2판 추가 사유 (%s, 준공 후 측량)]

○ 개정 내용:

* 제1호 표에 「준공 후 측량(신설)」 행을 지상라이다측량(신설) 행 앞에 더함 —— 제142조제7항이 성과 등의 종류를 이 별표에 맡김.
* 2판 전용 표 개체(t4316n)로 두어 1판의 표는 그대로 둠.""" % DATE

NOTE_ADD = (" 2026-12-05 준공 후 측량 협의 초안(07.연구진행\\준공측량)에 따라 응용측량 정의 조(제137조) "
            "제1호 보완과 제5호 신설, 개설 장 끝에 「준공 후 측량」 조(제142조) 신설, 지하시설물도 "
            "작성시기 조(제205조) 제3항 신설, 별표 17 성과패키지 표에 행 추가를 하였고, 조 하나가 늘어 "
            "제142조 뒤의 조 번호가 하나씩 밀립니다. 새 조의 사유에 확정 전 확인할 것 네 가지가 있습니다.")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def make_t4316n():
    src = io.open(os.path.join(OBJ, "t4316.xml"), encoding="utf-8").read()
    rows = re.findall(r"  <row>\n.*?\n  </row>\n", src, flags=re.S)
    k = [i for i, r in enumerate(rows) if ">지상라이다측량(신설)<" in r]
    assert len(k) == 1, k
    k = k[0]
    new = "  <row>\n" + "".join(
        '    <cell col="%d" row="%d">%s</cell>\n' % (c, k, esc(v)) for c, v in enumerate(ROW17)) + "  </row>\n"

    def bump(r):
        return re.sub(r'row="(\d+)"', lambda m: 'row="%d"' % (int(m.group(1)) + 1), r)

    head = src[:src.index(rows[0])]
    tail = src[src.index(rows[-1]) + len(rows[-1]):]
    body = "".join(rows[:k]) + new + "".join(bump(r) for r in rows[k:])
    nrows = len(rows) + 1
    head = head.replace('id="t4316"', 'id="t4316n"', 1)
    head = re.sub(r'rows="\d+"', 'rows="%d"' % nrows, head, count=1)
    out = head + body + tail
    assert out.count("<row>") == nrows
    return out, nrows


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    rev = doc["next"][0]
    tree = rev["tree"]
    if any(n.get("id") == NEW_ID for n in walk(tree)):
        raise SystemExit("이미 반영되어 있습니다 —— 멈춥니다.")

    pyeon, chap = find_chap(tree, "응용측량", "개설")
    jos = [c for c in chap["children"] if c.get("level") == "조"]
    d = next(c for c in jos if c.get("title") == "정의")
    last = chap["children"][-1]
    assert last.get("title") == "측량표지의 형상 등" and last["no"] == 141, last.get("title")
    ug = next(n for n in walk(tree) if n.get("level") == "조" and n.get("title") == "지하시설물도 작성시기")
    assert ug["no"] == 204
    anx = next(n for n in walk(tree) if n.get("id") == "nanx-별표-2")
    assert anx["annexRef"]["no"] == "17" and anx["body"].count('<img id="t4316"></img>') == 1

    # ㉠
    assert d["body"].count(DEF1_OLD) == 1
    d["body"] = d["body"].replace(DEF1_OLD, DEF1_NEW) + "\n" + DEF5
    r = d.get("reason") or ""
    assert r.count("용어 4개") == 1
    d["reason"] = r.replace("용어 4개", "용어 5개") + DEF_REASON_ADD

    before = {id(n): n.get("no") for n in walk(tree) if n.get("level") == "조"}

    # ㉡
    new = {"id": NEW_ID, "level": "조", "no": 142, "branch": 0, "title": "준공 후 측량",
           "body": NEW_BODY, "status": "신설", "legacyNo": "", "reason": NEW_REASON,
           "sourceRef": None, "history": [], "children": []}
    chap["children"].append(new)
    renumlib.renumber(tree)
    assert new["no"] == 142, new["no"]

    # ㉢
    move = {}
    for n in walk(tree):
        if n.get("level") == "조" and id(n) in before and before[id(n)] != n.get("no"):
            move[before[id(n)]] = n.get("no")
    log = []
    for n in walk(tree):
        if n is new or not n.get("body"):
            continue
        n["body"] = remap_body(n["body"], move, log, "제%s조" % n.get("no") if n.get("level") == "조" else (n.get("title") or "")[:20])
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

    # ㉣ (밀린 뒤 번호로 적는다)
    assert ug["no"] == 205
    ug["body"] = ug["body"] + "\n" + A_UG_ADD
    ug["reason"] = (ug.get("reason") or "") + UG_REASON_ADD

    # ㉤
    anx["body"] = anx["body"].replace('<img id="t4316"></img>', '<img id="t4316n"></img>', 1)
    anx["reason"] = (anx.get("reason") or "") + ANX_REASON_ADD
    t_xml, t_rows = make_t4316n()

    # ㉥ 개설 장 조문 수
    cr = chap.get("reason") or ""
    a, b = "이 장에 조문 5개를 둔다 — 이동 4개, 신설 1개.", "이 장에 조문 6개를 둔다 — 이동 4개, 신설 2개."
    assert cr.count(a) == 1
    chap["reason"] = cr.replace(a, b)
    n_jo = sum(1 for n in walk(pyeon.get("children") or []) if n.get("level") == "조")
    rev["note"] = (rev.get("note") or "") + NOTE_ADD

    print("정의 조 : 제%s조 (호 %d개)" % (d["no"], len(re.findall(r"(?m)^\d+\. ", d["body"]))))
    print("새 조   : 제%s조(%s) 항 %d개" % (new["no"], new["title"], NEW_BODY.count("\n") + 1))
    print("지하시설물도 작성시기 : 제%s조 항 %d개" % (ug["no"], len(re.findall(r"(?m)^[①-⑳]", ug["body"]))))
    print("밀린 조 : %d개 (제%s조 ~ 제%s조)" % (len(move), min(move), max(move)))
    print("옮긴 본문 인용 : %d곳" % len(log))
    for w, x, y in log:
        print("   %s : 제%d조 → 제%d조" % (w, x, y))
    print("고친 사유 : %d조" % rlog)
    print("응용측량 편 조 수(2판, 반영 뒤) : %d — 편 사유의 「조문 82개」는 1판 기준이라 그대로 둠" % n_jo)
    print("t4316n 행 수 : %d" % t_rows)

    if not WRITE:
        print("\n자료에 적으려면 --write 를 붙이십시오.")
        return
    io.open(os.path.join(OBJ, "t4316n.xml"), "w", encoding="utf-8", newline="\n").write(t_xml)
    ip = os.path.join(OBJ, "index.json")
    idx = json.load(io.open(ip, encoding="utf-8"))
    idx["t4316n"] = dict(idx["t4316"], article="별표 17 성과패키지의 구성(개정안 2판)", rows=t_rows)
    io.open(ip, "w", encoding="utf-8", newline="").write(json.dumps(idx, ensure_ascii=False, separators=(",", ":")))
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n담았습니다 —— draft2025.json next[0], objects/reg01/t4316n.xml")


if __name__ == "__main__":
    main()
