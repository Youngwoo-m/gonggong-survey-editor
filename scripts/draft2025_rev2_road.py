# -*- coding: utf-8 -*-
r"""작업규정 개정안 2판을 만든다 —— 1판에 도로대장 작성을 위한 도로 현황측량을 더한 판.

  근거 : 07.연구진행\도로대장전산화\이전버전\도로대장_현황측량_조문초안_20261121.md (협의용 hwpx 같은 자리)
         정밀도로지도와 MMS 측량 연계(⑥ 단서 보완, ⑪, ⑫)는 road_hdmap_link.py 가 더한다.
  자료 : data\draft2025.json 의 next[0] 에 1판의 조문 나무를 복사해 고친다.
         1판(본판)은 건드리지 아니한다.

  고치는 것
    ㉠ 노선측량 장 정의 조(제142조) 제1호에 「준공 후 현황 파악」을 더하고
       제7호 「도로 현황측량」을 끝에 붙인다.
    ㉡ 노선측량 장 끝(용지폭 말뚝 설치측량 다음)에 「도로 현황측량」 조를 신설한다.
       편집기와 weekly_set 이 조 번호를 차례로 다시 매기므로 초안의 가지번호
       제151조의2 는 제152조가 되고 뒤의 조가 하나씩 밀린다.
    ㉢ 밀린 조를 부르는 본문 인용을 defstruct.remap_body 로 옮긴다
       (「현행」ㆍ다른 법령ㆍ출처 표시 안의 번호는 옮기지 아니함).
       변경 사유는 현행 번호가 섞여 있으므로 조 스스로의 새 번호 문형만 고친다.

  python scripts\draft2025_rev2_road.py            보기만
  python scripts\draft2025_rev2_road.py --write    자료에 적는다 (next 가 있으면 멈춤)
"""
import copy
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

SRC = os.path.join(os.path.dirname(HERE), "data", "draft2025.json")
WRITE = "--write" in sys.argv


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def find_chap(tree, pyeon_title, chap_title):
    for p in tree:
        if p.get("level") == "편" and p.get("title") == pyeon_title:
            for c in p.get("children") or []:
                if c.get("level") == "장" and c.get("title") == chap_title:
                    return c
    raise SystemExit("못 찾음: %s 편 %s 장" % (pyeon_title, chap_title))


DEF1_OLD = "조사, 계획 및 설계 등에 이용되는 측량을 말한다."
DEF1_NEW = "조사, 계획, 설계 및 준공 후 현황 파악 등에 이용되는 측량을 말한다."
DEF7 = ("7. \"도로 현황측량\"이란 「도로법」 제56조에 따른 도로대장을 작성하거나 "
        "변경하기 위하여 준공되었거나 이미 사용 중인 도로의 선형, 폭원, 종단 및 "
        "횡단 형상과 도로시설물의 위치 및 제원을 측정하는 작업을 말한다.")

DEF_REASON_ADD = """

[2판 추가 사유 (2026-11-21)]

○ 현행의 문제:

* 노선측량의 정의가 조사, 계획 및 설계로 한정되어 준공 후 도로대장 작성을 위한 현황 측량이 들어설 자리가 없음.

○ 관련 근거:

* 「도로법」 제56조, 같은 법 시행규칙 제24조 및 별지 제22호서식(2025. 2. 14. 개정).
* 같은 규칙 부칙(국토교통부령 제1449호) 제2조 —— 기존 도로대장을 2031. 12. 31.까지 새 서식으로 다시 작성.

○ 개정 내용:

* 제1호 노선측량의 용도에 「준공 후 현황 파악」을 더함.
* 제7호 「도로 현황측량」을 신설함 —— 끝에 붙여 앞 호의 번호를 밀지 아니함."""

# 새 조의 본문 —— 인용 번호는 조 하나가 밀린 뒤의 번호로 적는다
# (제216조 도로시설물 제원의 표기는 제217조가 된다. 그 앞의 조는 그대로다)
NEW_BODY = "\n".join([
    "① 도로 현황측량은 「도로법 시행규칙」 제24조제2항에 따른 기하구조조서, 토공 및 배수조서, "
    "안전시설조서, 부대시설조서와 도로구역 및 접도구역 조서의 작성에 필요한 사항을 측정한다.",
    "② 도로 현황측량의 공정별 작업구분 및 순서는 다음 각 호와 같다.",
    "1. 작업수행계획",
    "2. 기준점 확인 및 가설수준점 설치",
    "3. 중심선 및 선형 요소 결정",
    "4. 종단측량 및 횡단측량",
    "5. 도로시설물 위치 및 제원 조사",
    "6. 정확도 관리",
    "7. 성과 등의 정리",
    "③ 선형 요소는 현지에서 측정한 도로 중심선으로부터 교점의 좌표를 정하고, 교각, 곡선반경, "
    "접선장, 곡선장, 곡선시점, 곡선종점, 중앙종거 및 직선장을 계산하여 정한다.",
    "④ 종단경사는 제148조에 따라 결정한 표고로 구간별 경사, 시점지반고 및 경사연장을 계산하고, "
    "폭원과 비탈면 및 옹벽의 높이는 제149조에 따른 횡단측량으로 정한다.",
    "⑤ 도로대장에 적는 시점, 종점 및 지점은 노선 기점으로부터 중심선을 따라 잰 거리로 표시하고, "
    "각 점의 평면직각좌표를 성과표에 함께 기록한다.",
    "⑥ 측량 방법은 제146조부터 제150조까지의 규정을 준용한다. 다만, 연장이 긴 구간이나 교통 "
    "통제가 어려운 구간은 제126조부터 제131조까지의 규정에 따른 차량기반 이동측량으로 취득할 수 있다.",
    "⑦ 평면도와 지형도면의 정확도는 제90조의 축척별 정확도를 따르고, 종단측량과 횡단측량의 "
    "정확도 관리는 제148조와 제149조를 따른다. 도면의 축척은 「도로법 시행규칙」 제32조제1항 "
    "각 호의 축척 이상으로 한다.",
    "⑧ 도로시설물의 제원은 제217조의 표기방법을 따른다.",
    "⑨ 도로구역과 접도구역의 저촉면적은 지적공부의 경계를 중첩하여 계산한다. 이때 필지의 경계를 "
    "새로 정하는 측량은 「공간정보의 구축 및 관리 등에 관한 법률」에 따른 지적측량으로 하며, "
    "이 조에 따른 측량으로 대신하지 아니한다.",
    "⑩ 성과는 다음 각 호와 같으며, 수치 성과는 「도로법 시행령」 제50조의3에 따른 도로대장 "
    "통합관리체계에 제출할 수 있는 형식으로 정리한다.",
    "1. 선형 요소, 종단경사 및 도로시설물의 위치와 제원 성과표",
    "2. 평면도, 종단면도 및 횡단면도",
    "3. 도로구역 및 접도구역 저촉면적 계산부",
    "4. 정확도 관리표",
    "5. 수치 성과",
])

NEW_REASON = """[변경 사유]

○ 현행 규정:

* 없음 —— 신설.

○ 현행의 문제:

* 「도로법 시행규칙」 제24조와 별지 제22호서식은 도로대장의 기재 항목만 정하고, 그 항목을 얻는 측량의 방법과 정확도는 정하지 아니함.
* 같은 규칙 부칙(국토교통부령 제1449호) 제2조에 따라 도로관리청은 기존 도로대장을 2031. 12. 31.까지 새 서식으로 다시 작성하여야 하므로 전국 규모의 측량 수요가 생김.
* 현행 노선측량은 조사, 계획 및 설계를 위한 측량으로 한정되어 준공 후 현황 측량을 다루지 아니함.

○ 관련 근거:

* 「도로법」 제56조, 같은 법 시행령 제50조의3, 같은 법 시행규칙 제24조, 제32조 및 별지 제22호서식(2025. 2. 14. 개정).
* 서식의 위치 표기는 시점, 종점, 지점과 방향뿐이며 좌표 칸이 없음. 측량 방법과 정확도도 서식에 없음.

○ 개정 사유:

* 도로대장 작성을 위한 측량을 노선측량 장에 신설함.
* 새 정확도 수치를 두지 아니하고 지형측량, 노선측량, 차량기반 이동측량과 도로시설물 제원 조문을 준용하여 기존 체계와 맞춤.
* 위치는 서식대로 거리로 적되 성과표에 평면직각좌표를 함께 남겨 통합관리체계와 다른 공간정보에서 다시 쓸 수 있게 함.

○ 개정 내용:

* 노선측량 장 끝에 이 조를 신설함 —— 협의 초안의 가지번호 제151조의2 는 번호를 다시 매겨 제152조가 되고 뒤의 조가 하나씩 밀림.

○ 확정 전 확인할 것:

* 서식 비고의 「국토교통부장관이 따로 정하는 세부 작성방법」의 존재와 내용.
* 도로 현황측량의 공공측량 해당 여부와 성과심사 대상 여부 —— 연구책임자 판단 사항.
* 제5항 좌표 병기에 대한 발주처와 도로관리 부서의 의견.
* 「도로기반시설물의 정보 및 시스템 유지관리 지침」 제3조가 인용하는 「공공측량작업규정 제128조제1호」의 개정 후 번호."""

NOTE = ("1판(개정안 초안 2025, 작업-1.25)에 도로대장 작성을 위한 도로 현황측량을 더한 판입니다. "
        "노선측량 장 정의 조에 제1호 보완과 제7호 신설, 장 끝에 「도로 현황측량」 조 신설(10개 항)이 "
        "바뀐 것이며, 조 하나가 늘어 그 뒤의 조 번호가 하나씩 밀립니다. 근거는 「도로법 시행규칙」 "
        "별지 제22호서식(2025. 2. 14. 개정) 확인 결과와 07.연구진행 의 협의 초안(2026-11-21)입니다. "
        "협의 전 초안이므로 확정 전 확인할 것 네 가지가 새 조의 사유에 적혀 있습니다.")


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    if doc.get("next") and WRITE:
        raise SystemExit("draft2025.json 에 이미 next 가 있습니다 —— 멈춥니다.")
    tree = copy.deepcopy(doc["tree"])

    chap = find_chap(tree, "응용측량", "노선측량")
    jos = [c for c in chap["children"] if c.get("level") == "조"]
    d = next(c for c in jos if c.get("title") == "정의")
    last = chap["children"][-1]
    assert last.get("title") == "용지폭 말뚝 설치측량", last.get("title")

    # ㉠ 정의 조
    assert d["body"].count(DEF1_OLD) == 1
    d["body"] = d["body"].replace(DEF1_OLD, DEF1_NEW) + "\n" + DEF7
    d["reason"] = (d.get("reason") or "") + DEF_REASON_ADD
    if d.get("status") not in ("신설",):
        d["status"] = "수정"

    before = {id(n): n.get("no") for n in walk(tree) if n.get("level") == "조"}

    # ㉡ 새 조
    new = {"id": "a-road-survey", "level": "조", "no": last["no"] + 1, "branch": 0,
           "title": "도로 현황측량", "status": "신설", "legacyNo": "",
           "body": NEW_BODY, "reason": NEW_REASON, "sourceRef": None, "history": []}
    chap["children"].append(new)
    renumlib.renumber(tree)

    # ㉢ 인용 옮기기
    move = {}
    for n in walk(tree):
        if n.get("level") == "조" and id(n) in before and before[id(n)] != n.get("no"):
            move[before[id(n)]] = n.get("no")
    log = []
    for n in walk(tree):
        if n is new or not n.get("body"):
            continue
        n["body"] = remap_body(n["body"], move, log, "제%s조" % n.get("no"))
    # 사유의 조 스스로 번호 —— 「제N조가 됨」 「제N조로 바뀜」 의 N 만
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

    print("정의 조 : 제%s조 (호 %d개)" % (d["no"], d["body"].count("\n") and len(re.findall(r"(?m)^\d+\. ", d["body"]))))
    print("새 조   : 제%s조(%s)" % (new["no"], new["title"]))
    print("밀린 조 : %d개 (제%s조 ~ 제%s조)" % (len(move), min(move) if move else "-", max(move) if move else "-"))
    print("옮긴 본문 인용 : %d곳" % len(log))
    for w, a, b in log[:40]:
        print("   %s : 제%d조 → 제%d조" % (w, a, b))
    print("고친 사유 : %d조" % rlog)

    rev = {"title": "개정안 2판 (도로대장 현황측량 추가)", "note": NOTE,
           "readonly": False, "tree": tree}
    if not WRITE:
        print("\n자료에 적으려면 --write 를 붙이십시오.")
        return
    doc["next"] = [rev]
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n담았습니다 —— draft2025.json next[0]")


if __name__ == "__main__":
    main()
