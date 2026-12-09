# -*- coding: utf-8 -*-
r"""개정안 2판 별표 17 의 별표 인용을 새 번호로 바꾸고, 별표 5 사유와 제106조제2항을 바로잡는다.

  계기 : 전자납품규격 작업(2026. 12. 9.)에서 드러난 개정안 자료의 결함.
  자료 : data\draft2025.json 의 next[0](2판)과 2판 전용 표 data\objects\reg01\t4316n.xml.
         1판(tree)과 1판 표 t4316, 현행 원문 reg01.json 은 건드리지 아니한다.

  고치는 것
    ㉠ 별표 17(성과패키지 구성, 표 t4316n) 셀의 「별표 N」 을 종전 번호(legacyNo)에서
       새 번호(annexRef.no)로 바꾼다. 대응은 2판 별표 목록에서 실행할 때 만들고,
       전자납품규격 산출물에서 쓴 대응(EXPECT)과 같은지 확인한다.
       종전 번호와 새 번호가 겹치므로(1, 2, 3, 4, 26~31, 43) 정규식 한 번으로 바꾼다.
    ㉡ 별표 5(종전 별표 15, 표정점설치 정확도 관리표) 사유에서 「번호도 그대로 둠」,
       「별표 번호는 15으로 현행과 같음」 과 겹쳐 적힌 번호 변경 문단 둘을 정리한다.
    ㉢ 제106조제2항 「배치ㆍ수량」 을 「배치, 수량」 으로 고친다(전자납품규격 신구대조표와 맞춤).

  실행
  python scripts\draft2025_rev2_annex17_renum.py            보기만 한다
  python scripts\draft2025_rev2_annex17_renum.py --write    자료에 적는다 (이미 적용되었으면 멈춤)
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "data", "draft2025.json")
XP = os.path.join(ROOT, "data", "objects", "reg01", "t4316n.xml")
WRITE = "--write" in sys.argv

# 전자납품규격 산출물에서 쓴 대응 (종전 -> 새). 실행 때 만든 대응과 맞대어 본다
EXPECT = {1: 22, 2: 23, 3: 1, 4: 2, 5: 24, 6: 25, 7: 3, 8: 26, 9: 27, 10: 28,
          11: 29, 12: 30, 13: 31, 14: 4, 26: 38, 27: 39, 28: 40, 29: 41,
          30: 42, 31: 43, 43: 47}

# 고친 뒤 표 t4316n 의 셀(행 1, 2, 3, 4, 9, 10 의 둘째 칸)이 되어야 할 글
AFTER_ROW1 = ("공공삼각점 성과표(별표 24 또는 별표 25) / 성과 수치데이터 / 공공삼각점망도 / "
              "관측기록부 / 계산부 / 공공기준점 점의 조서(별표 23) / 정확도 관리표(별표 1 또는 별표 2) / "
              "메타데이터 / 기준점현황조사서(별표 22) / 그 밖의 자료(측량표지 현황사진 등)")
BEFORE_ROW1 = ("공공삼각점 성과표(별표 5 또는 별표 6) / 성과 수치데이터 / 공공삼각점망도 / "
               "관측기록부 / 계산부 / 공공기준점 점의 조서(별표 2) / 정확도 관리표(별표 3 또는 별표 4) / "
               "메타데이터 / 기준점현황조사서(별표 1) / 그 밖의 자료(측량표지 현황사진 등)")

OLD_15_TAIL = ("○ 개정 사유:\n\n* 서식을 고치지 아니하고 그대로 이동.\n* 번호도 그대로 둠.\n\n"
               "○ 개정 내용:\n\n* 별표 번호는 15으로 현행과 같음.\n* 서식은 현행의 것을 그대로 씀.\n\n"
               "* 7편 체계에 맞추어 별표의 차례를 본문에 처음 나오는 순서로 다시 매겼다 — 종전 별표 15가 별표 5가 됨.\n"
               "* 서식과 내용은 달라지지 아니함.\n\n"
               "* 차례를 다시 매기면서 자리가 옮겨졌다 — 현행 별표 15가 이 개정안에서 별표 5이 됨.\n"
               "* 서식과 내용은 달라지지 아니함.")
NEW_15_TAIL = ("○ 개정 사유:\n\n* 서식을 고치지 아니하고 그대로 이동함.\n"
               "* 7편 체계에 맞추어 별표의 차례를 본문에 처음 나오는 순서로 다시 매김.\n\n"
               "○ 개정 내용:\n\n* 현행 별표 15가 이 개정안에서 별표 5가 됨.\n"
               "* 서식과 내용은 현행의 것을 그대로 씀.")

OLD_106 = "② 지상기준점과 검사점의 배치ㆍ수량 및 정확도 검증은"
NEW_106 = "② 지상기준점과 검사점의 배치, 수량 및 정확도 검증은"


def walk(ns):
    for x in ns:
        yield x
        yield from walk(x.get("children") or [])


def die(msg):
    print("멈춤:", msg)
    sys.exit(1)


def main():
    raw = io.open(SRC, encoding="utf-8").read()
    doc = json.loads(raw)
    if json.dumps(doc, ensure_ascii=False) != raw:
        die("draft2025.json 을 그대로 다시 쓸 수 없음(직렬화가 다름)")
    v2 = doc["next"][0]
    nodes = list(walk(v2["tree"]))

    # 종전 -> 새 번호 대응을 2판 별표 목록에서 만든다
    m = {}
    for x in nodes:
        a = x.get("annexRef")
        if not a or a.get("gubun") != "별표":
            continue
        lg = re.fullmatch(r"별표 (\d+)", x.get("legacyNo") or "")
        if lg:
            m[int(lg.group(1))] = int(a["no"])
    for k, v in EXPECT.items():
        if m.get(k) != v:
            die("대응이 다름: 종전 별표 %d -> 자료 %s, 기대 %d" % (k, m.get(k), v))
    print("대응 확인: 2판 별표 목록과 기대 대응 %d쌍이 같음" % len(EXPECT))

    # ㉠ 표 t4316n
    x = io.open(XP, encoding="utf-8").read()
    if AFTER_ROW1 in x:
        die("t4316n 은 이미 새 번호로 고쳐져 있음")
    if BEFORE_ROW1 not in x:
        die("t4316n 행 1 의 글이 예상과 다름")
    changes = []

    def cell_fix(cm):
        r, t = cm.group(3), cm.group(4)

        def one(nm):
            old = int(nm.group(1))
            if old not in EXPECT:
                die("대응표에 없는 별표 %d (행 %s)" % (old, r))
            changes.append((int(r), old, EXPECT[old]))
            return "별표 %d" % EXPECT[old]
        return cm.group(1) + re.sub(r"별표 (\d+)", one, t) + cm.group(5)

    # 셀 안의 「별표 N」 을 한 번에 바꾼다 (겹치는 번호가 이어 바뀌지 아니하게)
    x2 = re.sub(r'(<cell col="(\d+)" row="(\d+)"[^>]*>)(.*?)(</cell>)', cell_fix, x, flags=re.S)
    if AFTER_ROW1 not in x2:
        die("고친 뒤 t4316n 행 1 이 기대와 다름")
    if len(changes) != 23 or len({o for _, o, _ in changes}) != 21:
        die("바꾼 인용이 23곳(별표 21개)이 아님(%d곳)" % len(changes))

    # ㉡ 별표 5 사유
    n15 = [n for n in nodes if (n.get("annexRef") or {}).get("gubun") == "별표"
           and n["annexRef"].get("no") == "5" and n.get("legacyNo") == "별표 15"]
    if len(n15) != 1:
        die("별표 5(종전 15) 노드를 하나로 찾지 못함")
    r15 = n15[0]["reason"]
    if r15.count(OLD_15_TAIL) != 1:
        die("별표 5 사유의 끝 부분이 예상과 다름")
    n15[0]["reason"] = r15.replace(OLD_15_TAIL, NEW_15_TAIL)

    # ㉢ 제106조제2항
    n106 = [n for n in nodes if n.get("level") == "조" and n.get("no") == 106]
    if len(n106) != 1:
        die("제106조를 하나로 찾지 못함")
    b = n106[0]["body"]
    if b.count(OLD_106) != 1:
        die("제106조제2항의 「배치ㆍ수량」 을 하나로 찾지 못함")
    n106[0]["body"] = b.replace(OLD_106, NEW_106)

    # 보고
    print("\n㉠ 별표 17(t4316n) 인용 %d곳" % len(changes))
    for r, o, nw in changes:
        print("   행 %2d  별표 %d -> 별표 %d" % (r, o, nw))
    print("\n㉡ 별표 5 사유 끝 부분\n" + NEW_15_TAIL)
    print("\n㉢ 제106조제2항: %s" % NEW_106)

    # 남은 가운데점(이번 범위 밖, 세기만 함)
    cnt = {}
    for n in nodes:
        for f in ("body", "reason"):
            for ch in ("·", "ㆍ"):
                cnt[(f, ch)] = cnt.get((f, ch), 0) + (n.get(f) or "").count(ch)
    print("\n남은 가운데점(2판 본문, 사유): " + ", ".join(
        "%s %s %d" % (f, ch, c) for (f, ch), c in sorted(cnt.items())))

    if not WRITE:
        print("\n(보기만 함. 적으려면 --write)")
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    io.open(XP, "w", encoding="utf-8", newline="\n").write(x2)
    print("\n적었음: data/draft2025.json, data/objects/reg01/t4316n.xml")


if __name__ == "__main__":
    main()
