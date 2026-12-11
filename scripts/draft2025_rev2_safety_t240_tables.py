# -*- coding: utf-8 -*-
r"""개정안 2판 제240조의 두 표를 2판 전용 개체로 나누고 이름과 셀의 가운데점을 바로잡는다 (2026. 12. 11.).

  문제: 제240조 제2항과 제5항의 표(t4304, t4305)는 1판과 함께 쓰는 개체라서, 2판 본문이
        「도심과 주거」, 「도로와 교통」처럼 고친 환경 이름이 표에는 「도심·주거」, 「도로·교통」으로
        남아 있었음.
  처리: t4316n 의 선례(draft2025_rev2_postcon.py)와 같이 2판 전용 개체 t4304n, t4305n 을 떠서
        가운데점을 본문 문형에 맞춰 풀고, 2판 제240조 본문의 <img id> 만 새 개체로 바꿈.
        1판의 t4304, t4305 와 1판 본문은 그대로 둠.

  python scripts\draft2025_rev2_safety_t240_tables.py            보기만
  python scripts\draft2025_rev2_safety_t240_tables.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
OBJ = os.path.join(ROOT, "data", "objects", "reg01")
IDX = os.path.join(OBJ, "index.json")
WRITE = "--write" in sys.argv
NID = "n6-2-1"
DATE = "2026. 12. 11."

FIX = {
    "t4304": [
        ("도심·주거 및 일반 개활지", "도심과 주거 및 일반 개활지"),
        ("보행자·차량 혼재", "보행자와 차량 혼재"),
        ("도로·교통 인접 환경", "도로와 교통 인접 환경"),
        ("종·횡단측량", "종단측량, 횡단측량"),
        ("산악·급경사 및 원격지", "산악과 급경사 및 원격지"),
        ("추락·낙석", "추락과 낙석"),
        ("하천·수변 환경", "하천과 수변 환경"),
        ("건설·산업시설 환경", "건설과 산업시설 환경"),
        ("지하·밀폐공간 환경", "지하와 밀폐공간 환경"),
    ],
    "t4305": [
        ('article="도로·교통 인접 환경의', 'article="도로와 교통 인접 환경의'),
        ("도로·교통 환경의 특성", "도로와 교통 환경의 특성"),
        ("승인·협의사항", "승인 및 협의사항"),
        ("교통량·속도·시야·기상이", "교통량, 속도, 시야, 기상이"),
        ("정차·후진·개문·승하차 위험", "정차, 후진, 개문, 승하차 위험"),
        ("표지·콘·차단시설을", "표지, 콘, 차단시설을"),
    ],
}
REASON_ADD = ("\n* 제2항과 제5항의 표를 2판 전용 개체(t4304n, t4305n)로 나누어 환경 이름을 본문의 "
              "「도심과 주거」, 「도로와 교통」 등과 맞추고 셀의 가운데점을 풀었음. 1판의 표는 그대로 둠 (%s)." % DATE)


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    v2 = {n["id"]: n for n in walk(doc["next"][0]["tree"])}[NID]
    v1 = {n["id"]: n for n in walk(doc["tree"])}[NID]
    if '<img id="t4304n">' in v2["body"] or os.path.exists(os.path.join(OBJ, "t4304n.xml")):
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    idx = json.load(io.open(IDX, encoding="utf-8"))
    outs = {}
    for tid, reps in FIX.items():
        s = io.open(os.path.join(OBJ, tid + ".xml"), encoding="utf-8").read()
        assert s.count('id="%s"' % tid) == 1
        s = s.replace('id="%s"' % tid, 'id="%sn"' % tid, 1)
        for a, b in reps:
            assert s.count(a) == 1, (tid, a, s.count(a))
            s = s.replace(a, b)
        assert "·" not in s and "ㆍ" not in s, tid
        outs[tid + "n"] = s
        ent = dict(idx[tid])
        title = ent["article"].replace("도로·교통", "도로와 교통")
        ent["article"] = title + "(개정안 2판)"
        ent["preview"] = ent["preview"].replace("도로·교통", "도로와 교통")
        idx[tid + "n"] = ent
        print(tid + "n", ent)
    body = v2["body"]
    for tid in FIX:
        tag = '<img id="%s"></img>' % tid
        assert body.count(tag) == 1, tid
        body = body.replace(tag, '<img id="%sn"></img>' % tid)
    assert '<img id="t4304"></img>' in v1["body"] and '<img id="t4305"></img>' in v1["body"]
    if not WRITE:
        print("\n개체 2개, 2판 본문 1곳, 사유 1줄. 적용하려면 --write 를 붙이십시오.")
        return
    for tid, s in outs.items():
        io.open(os.path.join(OBJ, tid + ".xml"), "w", encoding="utf-8", newline="").write(s)
    with io.open(IDX, "w", encoding="utf-8", newline="") as f:
        json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))
    v2["body"] = body
    v2["reason"] = (v2.get("reason") or "").rstrip("\n") + REASON_ADD
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n적용함.")


if __name__ == "__main__":
    main()
