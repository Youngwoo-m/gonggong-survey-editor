# -*- coding: utf-8 -*-
r"""개정안 2판(next[0]) 제97조, 제100조, 제101조의 처리를 「유지」에서 「수정」으로 바꾼다 (2026. 12. 11.).

  세 조는 현행 제69조, 제71조, 제72조의 제1항(용어 정의)을 제92조(정의)의 호로 옮기고 나머지 항만 남겼으므로
  문언이 현행과 같지 아니함. 체계 개편 협의자료 모의 재검토(2026. 12. 11.) 지적에 따라 연구책임자가 정함.
  1. 처리(status) 유지 -> 수정
  2. 개정 사유 중 「문언을 그대로 둠」, 「지적된 것이 없음」 등 처리와 어긋나는 문장을 고침

  python scripts\draft2025_rev2_keep_to_amend.py                 보기만
  python scripts\draft2025_rev2_keep_to_amend.py --write         적용 (이미 적용되었으면 멈춤)
  python scripts\draft2025_rev2_keep_to_amend.py --src F --out G 다른 파일에 적용(커밋용)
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

PROB = "* 이 조문에는 연구 검토와 검토의견에서 지적된 것이 없음."
BASIS = "* 현행 규정을 그대로 둔다 — 따로 든 근거 없음."
NEWBASIS = "* 규정 체계 정비 — 이 장의 용어 정의를 장의 정의 조문(제92조)에 모음."


def prob(term):
    return f"* 제1항이 「{term}」의 뜻만 정하고 있어, 정의와 작업 기준이 한 조에 섞여 있음."


FIX = {
    "a78": [
        (PROB, prob("TS에 의한 세부측량")),
        (BASIS, NEWBASIS),
        ("* 편제와 문언을 그대로 둠.",
         "* 용어의 뜻만 정하던 제1항을 이 장의 정의 조문(제92조제1호)으로 옮기고, 나머지 항은 문언을 그대로 둠. 처리를 「유지」에서 「수정」으로 바로잡음" + D),
    ],
    "a80": [
        (PROB, prob("지상현황측량 편집")),
        (BASIS, NEWBASIS),
        ("* 현행 조문에 고칠 것이 없어 문언을 그대로 둠.",
         "* 용어의 뜻만 정하던 제1항을 이 장의 정의 조문(제92조제3호)으로 옮기고, 제2항은 문언을 그대로 둠. 처리를 「유지」에서 「수정」으로 바로잡음" + D),
    ],
    "a81": [
        ("* 용어의 뜻만 정하던 제1항을 이 장의 정의 조문으로 옮기고, 이 조에는 메타데이터 작성 기준만 남김.",
         "* 용어의 뜻만 정하던 제1항을 이 장의 정의 조문으로 옮기고, 이 조에는 메타데이터 작성 기준만 남김. 처리를 「유지」에서 「수정」으로 바로잡음" + D),
    ],
}


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    nodes = {n.get("id"): n for n in walk(doc["next"][0]["tree"])}
    done = 0
    for nid, reps in FIX.items():
        n = nodes[nid]
        if n.get("status") == "수정":
            done += 1
            continue
        assert n.get("status") == "유지", (nid, n.get("status"))
        r = n.get("reason") or ""
        for a, b in reps:
            assert r.count(a) == 1, (nid, a[:30])
            r = r.replace(a, b)
        print(f"제{n['no']}조 {n['title']}: 유지 -> 수정, 사유 {len(reps)}곳")
        n["status"] = "수정"
        n["reason"] = r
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
