# -*- coding: utf-8 -*-
r"""개정안 2판 제142조(준공 후 측량)의 연구진 제안 두 문장을 결정안으로 고친다.

  계기 : 2026. 12. 9. 사용자 결정. 제2항 후단은 검토 권고 다안, 제5항 후단은 라안
         (고친 문구 안 2). 검토 자료는 07.연구진행\남은일검토_20261205\01 파일.
  자료 : data\draft2025.json 의 next[0](2판) 노드 a-postcon-survey 만 고친다.

  실행
  python scripts\draft2025_rev2_postcon_decide.py            보기만 한다
  python scripts\draft2025_rev2_postcon_decide.py --write    자료에 적는다 (이미 적용되었으면 멈춤)
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "draft2025.json")

OLD2 = "이 경우 세부측량의 정확도는 제90조 표의 축척 500분의 1 기준에 따른다."
NEW2 = ("이 경우 세부측량은 축척 500분의 1 지형도를 작성하는 기준으로 하고, "
        "그 정확도는 제90조 표의 축척 500분의 1 기준에 따른다.")
OLD5 = "그 밖의 건설공사의 준공 후 측량으로 작성하는 도면도 이 지침을 준용할 수 있다."
NEW5 = ("그 밖의 건설공사의 준공 후 측량으로 작성하는 준공측량도면은 이 지침의 작성 기준을 "
        "준용하며, 같은 지침의 통보와 제출 절차는 준용하지 아니한다.")

R_OLD_ADD = "* 지하시설물도를 준공측량도면의 지하시설물 현황으로 쓸 수 있게 함(제205조제3항).\n"
R_NEW_ADD = R_OLD_ADD + (
    "* 제2항 후단 —— 지상현황측량을 준용하는 세부측량은 축척 500분의 1 지형도를 작성하는 기준으로 하고 "
    "정확도도 제90조 표의 축척 500분의 1 기준(수평위치 0.25m, 표고점 0.25m)으로 함. 축척별 관측 기준과 "
    "정확도를 같은 축척으로 묶어 해석 차이를 없애고, 제90조의 대상(지형도)과 맞춤. 준공측량도면의 축척은 "
    "제5항의 지침에 따르므로 측정 기준 축척과 도면 축척은 다름. 준공도면 지침의 1:1,200 축척은 제90조 표에 "
    "없고, 1/1,000 기준(수평위치 0.70m, 95% 환산 약 1.21m)은 도로 현황측량 제153조제5항의 최종 위치정확도"
    "(0.30m, 95%)보다 크게 느슨함. 1/500 기준도 95%로 환산하면 수평 약 0.43m(표 값을 원형 평균제곱근오차로 "
    "볼 때, 축별 값으로 보면 약 0.61m)로 제153조보다 느슨하나 가장 가까운 행임. 2026. 12. 9. 결정.\n"
    "* 제5항 후단 —— 통보 대상(시행령 별표 3)이 아닌 건설공사의 준공측량도면도 지침의 작성 기준을 따르게 하여 "
    "별표 17의 준공측량도면을 하나의 기준으로 심사하고, 제205조제3항이 통보 대상 밖의 관로 공사에도 쓰이게 함. "
    "작업규정은 통보 의무를 정할 수 없으므로 지침의 통보와 제출 절차는 준용하지 아니함. 2026. 12. 9. 결정.\n")

R_OLD_PENDING = (
    "* 제2항 후단의 정확도 —— 연구진 제안 문장. 제90조 표의 축척 1/1,000 기준(수평위치 0.70m)은 도로대장 "
    "심사기준보다 느슨하고 준공도면 지침의 1:1,200 축척은 표에 없어 축척 1/500 기준(수평위치 0.25m, "
    "표고점 0.25m)을 제안함.\n"
    "* 제5항 후단 —— 연구진 제안 문장. 시행령 별표 3의 통보 대상에 관로 공사와 건축물이 없어 통보 대상이 "
    "아닌 건설공사도 지침을 준용할 수 있게 함.\n"
    "* 공공기관이 발주한 건설공사의 준공 후 측량이 법 제2조제3호가목의 공공측량에 해당하는지 —— 연구책임자 판단 사항.\n")
R_NEW_PENDING = (
    "* 공공기관이 발주한 건설공사의 준공 후 측량이 법 제2조제3호가목의 공공측량에 해당하는지 —— 연구책임자 판단 "
    "사항. 제5항 후단은 이 판단을 전제로 함.\n"
    "* 제90조 표의 수평위치 값을 원형 평균제곱근오차로 볼지 축별 값으로 볼지와 그에 맞춘 95% 환산값.\n")


def find(ns, i):
    for n in ns:
        if n.get("id") == i:
            return n
        r = find(n.get("children") or [], i)
        if r:
            return r


def main():
    write = "--write" in sys.argv
    doc = json.load(io.open(PATH, encoding="utf-8"))
    n = find(doc["next"][0]["tree"], "a-postcon-survey")
    assert n and n.get("no") == 142, "제142조 노드를 찾지 못함"
    body, reason = n["body"], n.get("reason") or ""
    if NEW2 in body and NEW5 in body:
        print("멈춤: 이미 적용되었음")
        return
    for old, where in ((OLD2, body), (OLD5, body), (R_OLD_ADD, reason), (R_OLD_PENDING, reason)):
        assert where.count(old) == 1, "고칠 글을 찾지 못함: " + old[:40]
    n["body"] = body.replace(OLD2, NEW2).replace(OLD5, NEW5)
    n["reason"] = reason.replace(R_OLD_ADD, R_NEW_ADD).replace(R_OLD_PENDING, R_NEW_PENDING)
    print("제2항 후단:", NEW2)
    print("제5항 후단:", NEW5)
    print("사유: 개정 내용 2줄 추가, 확정 전 확인할 것 3줄을 2줄로 바꿈")
    if write:
        io.open(PATH, "w", encoding="utf-8", newline="\n").write(json.dumps(doc, ensure_ascii=False))
        print("적었음")
    else:
        print("(보기만 함. --write 로 적용)")


if __name__ == "__main__":
    main()
