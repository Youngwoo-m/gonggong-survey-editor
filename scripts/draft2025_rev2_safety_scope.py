# -*- coding: utf-8 -*-
r"""개정안 2판(next[0]) 제242조(밀폐공간 안전작업절차)의 적용 범위와 중복을 정리한다 (2026. 12. 10.).

  ㉠ 적용 범위: 제241조제2항은 밀폐공간 조문을 지하시설물측량 밖의 공공측량에도 적용한다고
     정하였으나, 제242조제1항과 제8항은 「지하시설물 조사(측량)를 위한」 작업으로 좁혀 어긋남.
     제1항, 제2항, 제8항의 한정어를 걷고, 도로 맨홀용인 별표 52 배치도는 도로의 맨홀 등에서
     작업하는 경우로 둠.
  ㉡ 중복: 제5항(관리기관이 용역 발주 때 안전관리 비용을 설계에 계상)이 제239조(안전관리비의
     계상 및 사용)와 겹침. 항 번호를 그대로 두어 제243조제3항의 「제242조제8항」 인용이 바뀌지
     아니하도록, 제5항을 제239조를 가리키는 항으로 고침.

  python scripts\draft2025_rev2_safety_scope.py            보기만
  python scripts\draft2025_rev2_safety_scope.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "data", "draft2025.json")
WRITE = "--write" in sys.argv
D = "2026. 12. 10."

FIX = [
    ("a196", "body", "① 지하시설물 조사를 위한 밀폐공간 작업 시에는", "① 밀폐공간 작업 시에는"),
    ("a196", "body", "6. 밀폐공간 내 질식사고 예방과 차량 통제 등을 위하여 별표 52의",
     "6. 도로에 있는 맨홀 등 밀폐공간에서 작업하는 경우에는 질식사고 예방과 차량 통제 등을 위하여 별표 52의"),
    ("a196", "body", "② 밀폐공간에 출입하고자 할 경우에는 지하시설물 관리기관과 사전 협의하여야 한다.",
     "② 밀폐공간에 출입하고자 할 경우에는 그 밀폐공간이 있는 시설물의 관리기관과 사전 협의하여야 한다."),
    ("a196", "body", "⑤ 관리기관이 시설물 측량용역을 발주하고자 할 때에는 안전관리를 위해 필요한 비용을 설계에 계상한다.",
     "⑤ 시설물 관리기관이 측량을 발주하는 경우 밀폐공간 작업의 안전관리비는 제239조에 따라 계상한다."),
    ("a196", "body", "⑧ 지하시설물측량을 위한 밀폐공간 작업 시 구비해야 할", "⑧ 밀폐공간 작업 시 구비해야 할"),
    ("a196", "reason",
     "* 밀폐공간에 들어가는 절차, 가스 농도를 재는 방법, 갖출 장비가 세 조에 나뉘어 있어 한 작업의 절차를 세 곳에서 찾아야 함.",
     "* 밀폐공간에 들어가는 절차, 가스 농도를 재는 방법, 갖출 장비가 세 조에 나뉘어 있어 한 작업의 절차를 세 곳에서 찾아야 함.\n"
     "* 제241조제2항은 밀폐공간 조문을 다른 공공측량 작업에도 적용한다고 정하나, 이 조의 제1항과 제8항은 지하시설물 조사를 위한 작업으로 한정하여 서로 어긋남.\n"
     "* 제5항(관리기관이 안전관리 비용을 설계에 계상)이 제239조(안전관리비의 계상 및 사용)와 겹침."),
    ("a196", "reason", "* 본문의 문언은 현행과 같고, 인용한 별표의 번호만 바뀐 번호로 맞춤.",
     "* 인용한 별표의 번호를 바뀐 번호로 맞춤.\n"
     "* 제241조제2항에 맞추어 제1항, 제2항, 제8항의 「지하시설물」 한정을 걷고, 별표 52 안전작업 배치도는 도로에 있는 맨홀 등에서 작업하는 경우에 따르게 함 (" + D + ").\n"
     "* 제5항은 안전관리비를 제239조에 따라 계상하도록 고쳐 계상 기준을 한 곳에 둠. 항 번호는 그대로 두어 제243조제3항의 제8항 인용이 바뀌지 아니함 (" + D + ")."),
]
EXPECT = {"a196": 242, "a191": 241, "n6-1-7": 239, "a194": 243}


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    by = {n["id"]: n for n in walk(doc["next"][0]["tree"])}
    for k, v in EXPECT.items():
        assert by[k]["no"] == v, (k, by[k]["no"])
    assert "제242조제8항" in by["a194"]["body"]
    todo = 0
    for nid, key, old, new in FIX:
        s = by[nid][key]
        if new in s and old not in s:
            continue
        assert s.count(old) == 1, (nid, key, old, s.count(old))
        by[nid][key] = s.replace(old, new)
        todo += 1
        print("%-6s %-6s %s\n%15s→ %s" % (nid, key, old[:80], "", new[:80]))
    if todo == 0:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    if not WRITE:
        print("\n%d곳. 적용하려면 --write 를 붙이십시오." % todo)
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n%d곳 적용함." % todo)


if __name__ == "__main__":
    main()
