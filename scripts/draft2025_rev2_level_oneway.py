# -*- coding: utf-8 -*-
"""개정안 2판 제49조(공공수준점측량의 구분)와 제51조(공공수준점측량 관측)에
연구진 최종안(07.연구진행/송영선/3,4급 편도관측 혀용 규정 보고(안).hwpx, 2026. 12.)의
3급과 4급 편도관측 허용을 담는다.

  제51조제2항제1호나목  3급 및 4급 편도관측 허용 단서와 요건 3개
  제51조제2항제1호다목  측점수는 왕복관측과 편도관측 모두 짝수
  제49조제3항 표 아래    편도관측에는 왕복관측값의 교차를 적용하지 않는다는 주

별표 7(2판 별표 3)의 관측방식 기재란 신설과 부칙은 이 스크립트가 고치지 아니함(별표 자료와 부칙 자리가
따로 있음). 기본 실행은 보기만 하고, --write 로 적용함. 이미 적용되었으면 멈춤.

python scripts/draft2025_rev2_level_oneway.py [--write]
"""
import io, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
PROTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(PROTO, "data", "draft2025.json")
D = json.load(io.open(P, encoding="utf-8"))
NL = chr(10)


def find(o, ident):
    if isinstance(o, dict):
        if o.get("id") == ident and o.get("level") == "조":
            return o
        for v in o.values():
            r = find(v, ident)
            if r:
                return r
    elif isinstance(o, list):
        for v in o:
            r = find(v, ident)
            if r:
                return r
    return None


T = D["next"][0]["tree"]
a37, a43 = find(T, "a37"), find(T, "a43")
assert a37 and a43 and a37["no"] == 49 and a43["no"] == 51, "조 위치가 바뀜"
if "편도관측" in a43["body"]:
    sys.exit("이미 적용됨")

# ── 제51조 나목과 다목
OLD_NA = "나. 관측은 모두 왕복관측으로 한다."
NEW_NA = (OLD_NA + " 다만, 3급 및 4급 공공수준점측량으로서 다음의 요건을 모두 갖춘 경우에는 편도관측으로 할 수 있다." + NL
          + "1) 관측노선이 서로 다른 기지점 2점 이상에 연결될 것" + NL
          + "2) 관측 전에 연결하는 기지점의 표석 이상 유무와 고시성과를 확인할 것" + NL
          + "3) 관측값은 데이터레코더 등에 전자적으로 기록할 것")
OLD_DA = "다. 수준표척은 2개를 1조로 하며, 왕복관측에서는 표척을 교환하고, 측점수는 짝수로 한다."
NEW_DA = "다. 수준표척은 2개를 1조로 하며, 왕복관측에서는 표척을 교환하고, 측점수는 왕복관측과 편도관측 모두 짝수로 한다."
b = a43["body"]
assert b.count(OLD_NA) == 1 and b.count(OLD_DA) == 1
b = b.replace(OLD_NA, NEW_NA).replace(OLD_DA, NEW_DA)

# ── 제49조제3항 표 아래 주(표 안의 「* S :」 주에 이어짐)
IMG = '<img id="151295853"></img>'
assert a37["body"].count(IMG) == 1
NOTE = "** 제51조제2항제1호나목 단서에 따른 편도관측으로 실시한 3급 및 4급 공공수준점측량에는 왕복관측값의 교차를 적용하지 않는다."
b37 = a37["body"].replace(IMG, IMG + NL + NOTE)


def add_reason(r, head, lines):
    key = "○ " + head + ":" + NL + NL
    assert r.count(key) == 1, head
    i = r.index(key) + len(key)
    return r[:i] + "".join("* " + s + NL for s in lines) + r[i:]


r43 = a43["reason"]
r43 = add_reason(r43, "개정 사유", [
    "3급과 4급은 편도관측으로도 허용범위를 충족하고 왕복관측과의 성과 차이가 수 밀리미터에 그침. 모든 노선에 왕복관측을 의무로 두면 정확도 확보 효과에 비해 관측 작업량(노선거리의 두 배) 부담이 큼.",
    "1급과 2급은 왕복관측값의 교차 허용범위가 엄격하고 실증 대상이 아니므로 왕복관측을 유지함.",
])
r43 = add_reason(r43, "개정 내용", [
    "제2항제1호나목에 3급 및 4급 공공수준점측량의 편도관측 허용 단서를 두고, 서로 다른 기지점 2점 이상 연결, 관측 전 기지점 확인, 전자 기록의 요건 3개를 모두 갖추도록 함.",
    "제2항제1호다목의 측점수 짝수 요건을 왕복관측과 편도관측 모두에 적용함.",
    "제33조제2항 단서(기지점 1점 폐합)는 고치지 아니함.",
    "근거: 고양, 파주, 양주 4개 노선(총 7.991킬로미터) 실증에서 원측량 편도 폐합차가 3급 허용범위의 34퍼센트에서 89퍼센트, 4급 허용범위의 20퍼센트에서 53퍼센트였고, 신설점 표고의 편도와 왕복 차이는 0.7밀리미터에서 3.7밀리미터였음(연구진 최종안, 2026. 12.).",
    "한계: 실증은 4개 노선, 레벨 1대의 자료이고 편도 성과는 왕복 관측의 왕로 값을 떼어 계산한 것이며, 전자 기록 요건을 적용한 자료가 아님.",
])
r37 = add_reason(a37["reason"], "개정 내용", [
    "제3항 표 아래에 주를 신설하여 제51조제2항제1호나목 단서에 따른 편도관측으로 실시한 3급과 4급에는 왕복관측값의 교차를 적용하지 아니함을 밝힘. 표 자체는 현행과 함께 쓰는 개체이므로 고치지 아니함.",
])

print("제51조 body 줄 수 %d -> %d" % (a43["body"].count(NL) + 1, b.count(NL) + 1))
print("제49조 body 줄 수 %d -> %d" % (a37["body"].count(NL) + 1, b37.count(NL) + 1))
if "--write" not in sys.argv:
    print("보기만 함. 적용하려면 --write")
    sys.exit(0)
a43["body"], a43["reason"], a37["body"], a37["reason"] = b, r43, b37, r37
with io.open(P, "w", encoding="utf-8", newline="") as f:
    f.write(json.dumps(D, ensure_ascii=False))
print("적용함")
