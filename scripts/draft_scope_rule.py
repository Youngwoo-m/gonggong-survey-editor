# -*- coding: utf-8 -*-
"""공공측량 대상 확대 안의 제3조제4항과 제5항을 작업규정 개정안 버전 2에 넣는다(2026-12-23).

근거: 07.연구진행/07.공공측량대상확대 의 검토자료(6쪽)와 A3 신구대조표(2026-12-22 항 번호 정리본).
- 제4항: 적용 대상을 사업 명칭이 아닌 측량의 성격으로 정함
- 제5항: 공공측량에 해당하는 건설공사 측량은 일반측량 작업규정이 아닌 이 규정을 따름
제3조의2(안)은 넣지 아니한다(협의 전).

사용:
  python scripts/draft_scope_rule.py           보기만
  python scripts/draft_scope_rule.py --write   적용
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "draft2025.json")

ADD = "\n".join([
    "",
    "④ 이 규정은 법 제2조제3호에 따른 공공측량에 적용한다. 사업이 설계용역, 안전진단, 유지관리 용역 등 측량 외의 명칭으로 발주되더라도 그 사업에 포함된 측량이 공공측량에 해당하면 또한 같다.",
    "⑤ 공공측량시행자가 건설공사의 설계, 시공, 준공 및 유지관리를 위하여 실시하는 측량으로서 공공측량에 해당하는 측량은 「일반측량 작업규정」이 아닌 이 규정을 따른다.",
])
REASON = [
    ("\n\n○ 관련 근거:\n\n",
     "\n* 설계용역이나 안전진단처럼 측량 외의 명칭으로 발주된 사업의 측량에도 이 규정이 적용되는지 문언에 드러나지 아니함."
     "\n* 「일반측량 작업규정」 제2조제2호와 제3조가 건설공사의 설계측량을 다루어, 공공측량에 해당하는 설계측량을 일반측량으로 처리하는 근거로 읽힐 수 있음."
     "\n\n○ 관련 근거:\n\n* 법 제2조제3호가목: 시행자와 사업 목적으로 공공측량을 정하며 측량의 규모나 사업 명칭을 요건으로 하지 아니함."
     "\n* 법 제2조제6호: 일반측량은 기본측량, 공공측량 및 지적측량 외의 측량임."
     "\n* 측량을 시행한 설계용역 12,500건 가운데 9,333건(74.7%)이 성과심사와 연결되지 아니함(공공측량 대상 확대 방안 검토자료)."
     "\n"),
    ("\n\n○ 개정 내용:\n\n",
     "\n* 적용 대상을 사업 명칭이 아닌 측량의 성격으로 확인하게 함. 고시로 법령의 공공측량 정의를 넓히는 것이 아니라 이미 해당하는 측량의 적용을 확인하는 것임."
     "\n* 공공측량에 해당하는 건설공사 측량이 따를 규정을 하나로 정함. 「일반측량 작업규정」을 함께 개정할지는 협의가 필요함."
     "\n\n○ 개정 내용:\n\n"),
    ("\n* 조 번호는 제3조로 현행과 같음.",
     "\n* 제4항을 신설하여 사업 명칭과 관계없이 공공측량에 해당하는 측량에 이 규정을 적용함을 밝힘 (2026. 12. 23.)."
     "\n* 제5항을 신설하여 공공측량에 해당하는 건설공사의 설계, 시공, 준공, 유지관리 측량은 「일반측량 작업규정」이 아닌 이 규정을 따르게 함 (2026. 12. 23.)."
     "\n* 조 번호는 제3조로 현행과 같음."),
]


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


raw = io.open(P, encoding="utf-8", newline="").read()
doc = json.loads(raw)
assert json.dumps(doc, ensure_ascii=False) == raw, "서식이 되쓰기와 맞지 아니함"
r = [n for n in walk(doc["next"][0]["tree"]) if n.get("id") == "a4"]
assert len(r) == 1
a = r[0]
if "\n④ " in a["body"]:
    sys.exit("이미 적용되어 있음")
assert (a["no"], a["status"]) == (3, "수정") and a["body"].split("\n")[-1].startswith("③ ")

a["body"] += ADD
for x, y in REASON:
    assert a["reason"].count(x) == 1, x
    a["reason"] = a["reason"].replace(x, y)
assert not set(a["body"] + a["reason"]) & set("·ㆍ→")
print(a["body"], "\n\n" + a["reason"])
if "--write" in sys.argv:
    io.open(P, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("적용함")
else:
    print("보기만 함. 적용하려면 --write")
