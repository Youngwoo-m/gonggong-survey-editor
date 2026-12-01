# -*- coding: utf-8 -*-
r"""개정안 2판(draft2025.json next[0])의 「도로 현황측량」 조에 정밀도로지도와 MMS 측량 연계를 더한다.

  ⑥ 단서 뒤에 정밀도로지도 갱신에 함께 쓸 때의 기준 충족 문장을 붙인다.
  ⑪ 정밀도로지도가 구축된 구간에서 그 성과를 도로시설물 위치 조사에 활용하는 항을 신설한다.
  ⑫ 정밀도로지도와 다른 구간을 확인하면 그 자료를 갱신에 활용할 수 있게 성과에 넣는 항을 신설한다.
  변경 사유의 개정 사유, 개정 내용, 확정 전 확인할 것에 각각 덧붙인다.

  근거 : 「정밀도로지도의 구축 및 갱신 등에 관한 규정」(reg18) 제4조제3항, 제12조, 제17조,
         제20조, 제21조, 제29조제1항과 제3항, 2판 제127조부터 제132조까지

  python scripts\road_hdmap_link.py            보기만
  python scripts\road_hdmap_link.py --write    자료에 적는다 (이미 적혀 있으면 멈춤)
"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "draft2025.json")
WRITE = "--write" in sys.argv

OLD6 = "제126조부터 제131조까지의 규정에 따른 차량기반 이동측량으로 취득할 수 있다."
NEW6 = (OLD6 + " 이 경우 그 성과를 정밀도로지도의 갱신에도 쓰려면 제132조에 따른 「정밀도로지도의 구축 및 "
        "갱신 등에 관한 규정」의 장비 검정, 기준점 및 위치정확도 기준을 함께 충족하여야 한다.")
P11 = ("⑪ 제132조에 따른 정밀도로지도가 구축된 구간에서는 그 성과를 도로시설물의 위치 조사에 활용할 수 있다. "
       "이 경우 정밀도로지도가 갱신된 뒤에 바뀐 도로시설물과 종단경사, 횡단 형상 등 정밀도로지도로 정할 수 없는 "
       "사항은 이 조에 따라 측량하여 보완하고, 타원체고는 국토지리정보원장이 고시한 합성지오이드모델로 표고로 "
       "변환하여 사용한다.")
P12 = ("⑫ 도로 현황측량 결과 정밀도로지도와 다른 구간을 확인한 경우에는 그 구간의 위치와 변경 내용 및 제6항 "
       "단서에 따라 취득한 점군과 사진을 정밀도로지도의 갱신에 활용할 수 있도록 성과에 포함할 수 있다.")

ADD = {
    "○ 개정 사유:\n\n": [
        "* 도로대장 작성을 위한 MMS 측량과 정밀도로지도 구축 및 갱신을 위한 MMS 측량이 같은 도로를 따로 "
        "취득하므로, 한 번 취득한 자료를 두 성과에 함께 쓸 수 있게 함.",
        "* 「정밀도로지도의 구축 및 갱신 등에 관한 규정」 제29조제3항은 도로관리청이 도로 변화 구간의 MMS "
        "표준자료를 제작하면 갱신 작업순서 일부를 생략하도록 정하므로, 도로 현황측량 성과가 그 자료가 될 수 "
        "있게 연결함.",
    ],
    "○ 개정 내용:\n\n": [
        "* 제6항 단서에 정밀도로지도 갱신에 함께 쓸 때의 기준 충족 문장을 더함.",
        "* 제11항(정밀도로지도 성과의 활용과 표고 변환)과 제12항(정밀도로지도 갱신 자료 제공)을 신설함.",
    ],
    "○ 확정 전 확인할 것:\n\n": [
        "* 정밀도로지도 위치정확도(95% 신뢰구간 0.25미터)가 제7항의 도면 축척별 정확도를 충족하는지.",
        "* 「자율주행자동차 상용화 촉진 및 지원에 관한 규정」 제15조와 제17조 원문(도로관리청의 MMS 표준자료 "
        "제작과 변경 통보).",
        "* 정밀도로지도 데이터 모델 기관표준의 객체와 별지 제22호서식 조서 항목의 대응.",
    ],
}


def walk(ns):
    for x in ns:
        yield x
        yield from walk(x.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    x = next(n for n in walk(doc["next"][0]["tree"]) if n.get("title") == "도로 현황측량")
    if "⑪" in x["body"]:
        raise SystemExit("이미 ⑪ 이 있습니다 —— 멈춥니다.")
    assert x["body"].count(OLD6) == 1
    body = x["body"].replace(OLD6, NEW6) + "\n" + P11 + "\n" + P12
    r = x["reason"]
    for head, lines in ADD.items():
        i = r.index(head) + len(head)
        j = r.find("\n\n○", i)
        j = len(r) if j < 0 else j
        r = r[:j] + "\n" + "\n".join(lines) + r[j:]
    print("제%s조(%s)" % (x["no"], x["title"]))
    print(body[-900:])
    print("----")
    print(r[-1600:])
    if not WRITE:
        print("\n자료에 적으려면 --write 를 붙이십시오.")
        return
    x["body"], x["reason"] = body, r
    nt = doc["next"][0]
    nt["note"] = nt["note"].replace("「도로 현황측량」 조 신설(10개 항)",
                                    "「도로 현황측량」 조 신설(12개 항, 정밀도로지도와 MMS 측량 연계 포함)")
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n담았습니다 —— draft2025.json next[0]")


if __name__ == "__main__":
    main()
