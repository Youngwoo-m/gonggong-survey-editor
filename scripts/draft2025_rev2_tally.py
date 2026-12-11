# -*- coding: utf-8 -*-
r"""개정안 2판(next[0]) 편과 장의 개정 사유에 적힌 조문 개수 문장을 실제 처리(status)로 다시 센다 (2026. 12. 11.).

  계기 : 2026. 12. 11. 사용자 지시 「편과 장의 조문 개수 문장도 다시 세어 고쳐줘」.
         조를 옮기고, 새로 두고, 처리를 바꾼 뒤 32곳 가운데 23곳 이상이 실제와 어긋나 있었음.
  고치는 문장
  1. 「* 이 편(장)에 조문 N개를 둔다 — 유지 a개, 이동 b개, 이동/수정 c개, 수정 d개, 신설 e개.」
     개수와 처리별 내역을 아래 조(level 조, 삭제 아님)의 status 로 다시 적는다.
     차례는 처음 지은 scripts\draft2025_detail.py 와 같이 유지, 이동, 이동/수정, 수정, 신설.
     「——」와 가운데점이 섞인 표기도 이 꼴로 맞춘다.
     다만 「—」 뒤가 처리 내역이 아닌 설명 글(제4편 제3장)이면 N 만 맞춘다.
  2. 「* 이 편(장)에 둘 조문 N개 가운데 M건이 ...」 의 N 만 맞춘다(M 은 연구 검토 지적 수라 그대로).
  건드리지 않는 것 : 「이 장으로 가져온 현행 조문 N개」(현행 기준 개수), 삭제 묶음, 조의 사유.

  다시 돌려도 되는 스크립트임(조가 바뀌면 또 돌림).
  python scripts\draft2025_rev2_tally.py                 보기만
  python scripts\draft2025_rev2_tally.py --write         적용 (고칠 것이 없으면 멈춤)
  python scripts\draft2025_rev2_tally.py --src F --out G 다른 파일에 적용(커밋용)
"""
import collections, io, json, os, re, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
args = sys.argv[1:]
SRC = args[args.index("--src") + 1] if "--src" in args else os.path.join(ROOT, "data", "draft2025.json")
OUT = args[args.index("--out") + 1] if "--out" in args else SRC
WRITE = "--write" in args or "--out" in args
ORDER = [("유지", "유지"), ("이동", "이동"), ("이동·수정", "이동/수정"), ("수정", "수정"), ("신설", "신설")]
KINDS = r"(?:유지|이동|이동/수정|이동ㆍ수정|이동·수정|수정|신설|통합)"
RE_SET = re.compile(r"^\* 이 (편|장)에 조문 (\d+)개를 둔다 —+ ?(.*)$")
RE_TALLY = re.compile(rf"^{KINDS} \d+개(?:, {KINDS} \d+개)*\.?$")
RE_FIND = re.compile(r"^(\* 이 (?:편|장)에 둘 조문 )(\d+)(개 가운데 .*)$")


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def count(node):
    c = collections.Counter(x.get("status") for x in walk(node.get("children") or [])
                            if x.get("level") == "조" and not x.get("isDeleted"))
    unknown = set(c) - {k for k, _ in ORDER}
    assert not unknown, (node.get("id"), unknown)
    return sum(c.values()), c


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    changed = 0
    for n in walk(doc["next"][0]["tree"]):
        if n.get("level") not in ("편", "장") or n.get("isDeleted") or n.get("id") == "del-group":
            continue
        r = n.get("reason") or ""
        if "조문" not in r:
            continue
        total, c = count(n)
        lines = r.split("\n")
        for i, line in enumerate(lines):
            new = line
            m = RE_SET.match(line)
            if m:
                rest = m.group(3)
                if RE_TALLY.match(rest):
                    bits = [f"{shown} {c[k]}개" for k, shown in ORDER if c.get(k)]
                    new = f"* 이 {m.group(1)}에 조문 {total}개를 둔다 — " + ", ".join(bits) + "."
                else:
                    new = f"* 이 {m.group(1)}에 조문 {total}개를 둔다 — {rest}"
            m = RE_FIND.match(line)
            if m:
                new = f"{m.group(1)}{total}{m.group(3)}"
            if new != line:
                changed += 1
                print(f"{n['level']} {n.get('no')} {n['title']}\n   전: {line}\n   후: {new}")
                lines[i] = new
        n["reason"] = "\n".join(lines)
    if not changed:
        print("고칠 것이 없음, 멈춤")
        return
    print(f"고친 문장 {changed}개")
    if WRITE:
        io.open(OUT, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
        print("적용:", OUT)
    else:
        print("보기만 함 (--write 로 적용)")


main()
