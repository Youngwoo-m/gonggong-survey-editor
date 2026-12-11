# -*- coding: utf-8 -*-
r"""개정안 2판(next[0])의 상태 「유지」, 「이동」 조 본문에 남은 가운데점을 고치고 처리와 사유를 맞춘다 (2026. 12. 11.).

  계기 : 2026. 12. 11. 사용자 지시 「남은 조의 가운데점도 고치고 상태와 사유 바꿔줘」.
         scripts\draft2025_rev2_middot.py 는 이 조들을 현행 고시 글 그대로라 하여 남겼음.
  바꾸는 것
  1. body 의 가운데점을 middot 스크립트와 같은 규칙으로 고침
     (지형ㆍ지물은 「지형, 지물」, 교차ㆍ분기하거나는 「교차하거나 분기하거나」 등)
  2. 처리(status) 유지 -> 수정, 이동 -> 이동·수정(화면 코드의 열거값)
  3. 개정 사유의 「본문은 현행과 같음」 등 처리와 어긋나는 문장을 고침
  남기는 것
  - 제247조 「훈령ㆍ예규 등의 발령 및 관리에 관한 규정」 (법령 이름 원문)

  python scripts\draft2025_rev2_middot_hold.py                 보기만
  python scripts\draft2025_rev2_middot_hold.py --write         적용 (이미 적용되었으면 멈춤)
  python scripts\draft2025_rev2_middot_hold.py --src F --out G 다른 파일에 적용(커밋용)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
args = sys.argv[1:]
SRC = args[args.index("--src") + 1] if "--src" in args else os.path.join(ROOT, "data", "draft2025.json")
OUT = args[args.index("--out") + 1] if "--out" in args else SRC
WRITE = "--write" in args or "--out" in args
D = " (2026. 12. 11.)."
SAME = "* 본문은 현행과 같음."
MOVE = "처리를 「이동」에서 「이동 및 수정」으로 바로잡음" + D


# id: (기대 상태, 새 상태, body 치환 [(old, new, 개수)], reason 치환 [(old, new)])
FIX = {
    "a32": ("이동", "이동·수정",
            [("분산ㆍ공분산 행렬", "분산공분산 행렬", 1), ("분산행렬ㆍ공분산행렬", "분산공분산 행렬", 1)],
            [("* 「분산/공분산 행렬」 로 통일함.", "* 「분산공분산 행렬」로 통일함."),
             (SAME, "* 본문의 「분산 공분산 행렬」 표기 두 곳을 「분산공분산 행렬」로 통일함. " + MOVE)]),
    "a94": ("유지", "수정",
            [("지형ㆍ지물", "지형, 지물", 1)],
            [("* 현행 규정을 그대로 둔다 — 따로 든 근거 없음.",
              "* 표기 정비 — 개정안의 나열 표기를 쉼표와 「및」으로 통일함."),
             ("* 현행 조문에 고칠 것이 없어 문언을 그대로 둠.",
              "* 현행 조문의 내용은 그대로 두고 나열 표기만 고침."),
             (SAME, "* 본문의 나열 표기를 「지형, 지물」로 고침. 처리를 「유지」에서 「수정」으로 바로잡음" + D)]),
    "a239": ("이동", "이동·수정",
             [("위치ㆍ기하정보", "위치정보와 기하정보", 1)],
             [(SAME, "* 본문의 나열 표기를 「위치정보와 기하정보」로 고침. " + MOVE)]),
    "a241": ("이동", "이동·수정",
             [("위치ㆍ기하정보", "위치정보와 기하정보", 1)],
             [(SAME, "* 본문의 나열 표기를 「위치정보와 기하정보」로 고침. " + MOVE)]),
    "a245": ("이동", "이동·수정",
             [("개발ㆍ이용ㆍ관리에", "개발, 이용 및 관리에", 1)],
             [(SAME, "* 본문의 나열 표기를 「개발, 이용 및 관리」로 고침. " + MOVE)]),
    "a205": ("이동", "이동·수정",
             [("지형ㆍ지물", "지형, 지물", 4)],
             [(SAME, "* 본문의 나열 표기를 「지형, 지물」로 고침(4곳). " + MOVE)]),
    "a206": ("이동", "이동·수정",
             [("교차ㆍ분기하거나", "교차하거나 분기하거나", 1)],
             [(SAME, "* 본문의 나열 표기를 「교차하거나 분기하거나」로 고침. " + MOVE)]),
}


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    nodes = {n.get("id"): n for n in walk(doc["next"][0]["tree"])}
    done = 0
    for nid, (old_st, new_st, breps, rreps) in FIX.items():
        n = nodes[nid]
        if n.get("status") == new_st and "ㆍ" not in (n.get("body") or ""):
            done += 1
            continue
        assert n.get("status") == old_st, (nid, n.get("status"))
        b = n.get("body") or ""
        for a, c, k in breps:
            assert b.count(a) == k, (nid, a, b.count(a))
            b = b.replace(a, c)
        assert "ㆍ" not in b and "·" not in b, (nid, "가운데점 남음")
        r = n.get("reason") or ""
        for a, c in rreps:
            assert r.count(a) == 1, (nid, a[:30], r.count(a))
            r = r.replace(a, c)
        print(f"제{n['no']}조 {n['title']}: {old_st} -> {new_st}, 본문 {sum(k for _, _, k in breps)}곳, 사유 {len(rreps)}곳")
        n["status"], n["body"], n["reason"] = new_st, b, r
    if done == len(FIX):
        print("이미 적용됨, 멈춤")
        return
    if done:
        sys.exit("일부만 적용된 상태, 멈춤")
    if WRITE:
        io.open(OUT, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
        print("적용:", OUT)
    else:
        print("보기만 함 (--write 로 적용)")


main()
