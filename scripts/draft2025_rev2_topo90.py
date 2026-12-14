# -*- coding: utf-8 -*-
r"""개정안 버전 2 제90조(지형도의 정확도)에 연구진 최종안(2026. 12. 13.)을 넣는다.

  근거: 07.연구진행/19.송영선/지형도 정확도 개정보고(안).hwpx
        협의자료 07.연구진행/16.지형도정확도/01_지형도정확도_정합화_협의자료_20261209
  - 본문: 한 항. 「지형도의 위치정확도는 평균제곱근오차(RMSE)로 계산하며, 그 표준은 다음과 같다.
    (95% 신뢰구간에서 평면위치 정확도=1.7308×RMSExy, 수직위치 정확도=1.9600×RMSEh)」
  - 표: 현행 표(151295917, 현행 제62조와 함께 씀)는 그대로 두고 개정안 전용 표 151295917n 을
    data/objects/reg01 에 새로 둠. 축척, 구분, 절대정확도(신뢰도 95%), 최대오차
    (최종안 표의 「(참고) 정위치편집 기준」 칸은 비교용이라 넣지 아니함)
  - 값: 현행 표준편차에 수평 1.7308 x 0.5, 수직 1.9600 을 곱하고 소수 둘째 자리에서 반올림,
    최대오차는 그 2배. 최종안 표와 같은지 assert 로 대조함
  - 버전 2 제2항은 삭제하고 그 내용을 본문으로 옮김(사유에 밝힘)

  python scripts\draft2025_rev2_topo90.py            보기만
  python scripts\draft2025_rev2_topo90.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys
from decimal import Decimal, ROUND_HALF_UP

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
OBJ = os.path.join(ROOT, "data", "objects", "reg01")
OLD_ID, NEW_ID = "151295917", "151295917n"
WRITE = "--write" in sys.argv

# 현행 제62조 표(표준편차, m): 축척, 수평위치, 표고점, 등고선
CUR = [("1/250", "0.12", "0.25", "0.5"), ("1/500", "0.25", "0.25", "0.5"),
       ("1/1,000", "0.70", "0.33", "0.5"), ("1/2,500", "1.75", "0.66", "1.0"),
       ("1/5,000", "3.50", "1.66", "2.5"), ("1/10,000", "7.00", "3.33", "5.0")]
# 연구진 최종안 표(절대정확도 95%): 수평, 표고점, 등고선
FINAL = {"1/250": ("0.10", "0.49", "0.98"), "1/500": ("0.22", "0.49", "0.98"),
         "1/1,000": ("0.61", "0.65", "0.98"), "1/2,500": ("1.51", "1.29", "1.96"),
         "1/5,000": ("3.03", "3.25", "4.90"), "1/10,000": ("6.06", "6.53", "9.80")}
KINDS = ("수평위치(X, Y)", "수직위치(표고점)", "수직위치(등고선)")
Q = Decimal("0.01")


def values():
    out = []
    for s, h, p, c in CUR:
        v = [(Decimal(h) * Decimal("1.7308") * Decimal("0.5")).quantize(Q, ROUND_HALF_UP),
             (Decimal(p) * Decimal("1.9600")).quantize(Q, ROUND_HALF_UP),
             (Decimal(c) * Decimal("1.9600")).quantize(Q, ROUND_HALF_UP)]
        assert tuple(str(x) for x in v) == FINAL[s], (s, v)
        out.append((s, [(str(x), str(x * 2)) for x in v]))
    return out


BODY = ("지형도의 위치정확도는 평균제곱근오차(RMSE)로 계산하며, 그 표준은 다음과 같다."
        "(95% 신뢰구간에서 평면위치 정확도=1.7308×RMSExy, 수직위치 정확도=1.9600×RMSEh)"
        '<img id="' + NEW_ID + '"></img>')

REASON = """[변경 사유]

○ 현행 규정:

* 제62조(지형도의 정확도) — 제3편 제1장. 정확도를 축척별 수평위치, 표고점, 등고선의 표준편차로 정함.

○ 현행의 문제:

* 표의 수치가 표준편차이고 신뢰수준과 최대오차가 없어, 「수치지형도 작성 작업 및 성과에 관한 규정」 제13조제4항(정위치편집 기준, 평균제곱근오차로 계산한 95% 절대정확도와 최대오차)과 같은 성과를 직접 견줄 수 없음.
* 같은 95% 기준으로 환산하면 현행은 정위치편집 기준의 약 4배(수평위치), 약 2.2배(수직위치)여서 수평위치 허용범위가 지나치게 넓음.
* 표준편차는 성과 전체가 한쪽으로 밀리는 오차(계통오차)를 반영하지 못함.

○ 관련 근거:

* 「수치지형도 작성 작업 및 성과에 관한 규정」 제13조제4항 — 위치정확도를 평균제곱근오차로 계산한 절대정확도(신뢰도 95%)와 최대오차로 정함.
* 개정안 제19조(정확도의 표기) — 허용오차에 신뢰수준을 함께 밝히게 함.
* 연구진 최종안 「지형도 정확도 규정(제62조) 개정(안)」(2026. 12.)과 고양시 사리현동 1/1,000 지형도(2도엽) 실증(현황측량 TS 434점, VRS 560점).

○ 개정 사유:

* 표현 방식을 수치지형도 규정과 같게 하여 두 성과를 같은 지표와 신뢰수준으로 견주게 하고, 최대오차를 두어 허용값의 뜻과 판정 기준을 분명히 함.
* 수평위치는 허용범위를 현행의 절반으로 줄이되(1/1,000 0.61m, 정위치편집 기준 0.3m의 약 2배) 공공측량 지형도의 다양한 제작 여건을 고려해 정위치편집 기준보다 여유를 둠. 수직위치는 현행이 이미 정위치편집 기준의 약 2.2배여서 현행 수준을 유지함.
* 조정비율 0.5는 실증으로 확인하며, 실증 95% 값이 0.61m를 넘으면 그 값을 만족하도록 조정비율을 높임.

○ 개정 내용:

* 앞에 조문을 새로 넣어 현행 제62조가 제90조가 됨.
* 본문을 「지형도의 위치정확도는 평균제곱근오차(RMSE)로 계산하며, 그 표준은 다음과 같다.」로 하고 95% 신뢰구간의 산식(평면위치 1.7308×RMSExy, 수직위치 1.9600×RMSEh)을 함께 적음.
* 표는 축척과 항목(수평위치, 표고점, 등고선)을 그대로 두고, 값을 절대정확도(신뢰도 95%)와 최대오차로 바꿈. 절대정확도는 현행 표준편차에 수평위치 1.7308×0.5, 수직위치 1.9600을 곱한 값이고, 최대오차는 그 2배임(정위치편집 기준과 같은 비율).
* 버전 2의 제2항(평균제곱근오차로 판정하고 95% 환산값을 함께 적음)은 삭제함. 계산 방식과 95% 신뢰구간 산식을 본문이, 95% 값을 표가 직접 정하므로 따로 둘 필요가 없음. 내용은 이 조 본문과 표가 이어받음.
* 제90조를 인용하는 제106조제1항, 제131조제5항, 제150조제2항, 제215조제3항제3호와 별표 58 비고 3은 문구를 고치지 아니하며, 적용 값만 이 표의 값으로 바뀜."""


def table_xml(rows):
    L = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<table id="%s" article="제90조(개정안)" rows="%d" cols="4" source="연구진 최종안(2026. 12. 13.)" '
         'tw="34893" cw="6000,12000,9893,7000">' % (NEW_ID, 1 + 3 * len(rows))]
    L.append("  <row>")
    for i, h in enumerate(("축척", "구분", "절대정확도(신뢰도 95%)", "최대오차")):
        L.append('    <cell col="%d" row="0" header="1">%s</cell>' % (i, h))
    L.append("  </row>")
    r = 1
    for s, vals in rows:
        for k, (kind, (a, m)) in enumerate(zip(KINDS, vals)):
            L.append("  <row>")
            if k == 0:
                L.append('    <cell col="0" row="%d" rowspan="3">%s</cell>' % (r, s))
            L.append('    <cell col="1" row="%d">%s</cell>' % (r, kind))
            L.append('    <cell col="2" row="%d">%sm</cell>' % (r, a))
            L.append('    <cell col="3" row="%d">%sm</cell>' % (r, m))
            L.append("  </row>")
            r += 1
    L.append("</table>")
    return "\n".join(L) + "\n"


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    rows = values()
    doc = json.load(io.open(SRC, encoding="utf-8"))
    node = next(n for n in walk(doc["next"][0]["tree"]) if n.get("level") == "조" and n.get("no") == 90)
    assert node["title"] == "지형도의 정확도" and node["legacyNo"] == "제62조"
    if node["body"] == BODY:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    assert '<img id="%s">' % OLD_ID in node["body"] and "② 제1항 표의 정확도는" in node["body"], "제90조가 예상과 다름"
    xml = table_xml(rows)
    ixp = os.path.join(OBJ, "index.json")
    ix = json.load(io.open(ixp, encoding="utf-8"))
    meta = {"kind": "table", "article": "제90조(개정안)", "rows": 1 + 3 * len(rows), "cols": 4,
            "preview": "축척 | 구분 | 절대정확도(신뢰도 95%) | 최대오차"}
    print("제90조 본문:", BODY[:60], "...")
    print("표 %s: %d행 4열" % (NEW_ID, meta["rows"]))
    for s, v in rows:
        print("  %-9s %s" % (s, ", ".join("%s/%s" % x for x in v)))
    if not WRITE:
        print("\n보기만 한 것임. 적용하려면 --write 를 붙일 것.")
        return
    node["body"] = BODY
    node["reason"] = REASON
    ix[NEW_ID] = meta
    io.open(os.path.join(OBJ, NEW_ID + ".xml"), "w", encoding="utf-8", newline="\n").write(xml)
    io.open(ixp, "w", encoding="utf-8", newline="\n").write(json.dumps(ix, ensure_ascii=False))
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n고쳤습니다: draft2025.json 제90조, %s.xml, index.json" % NEW_ID)


if __name__ == "__main__":
    main()
