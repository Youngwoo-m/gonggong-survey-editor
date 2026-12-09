# -*- coding: utf-8 -*-
r"""개정안 2판 별표 사유문에서 번호가 바뀐 별표를 「번호가 그대로」라고 적은 모순을 정리한다.

  계기 : draft2025_rev2_annex17_renum.py 로 별표 5(종전 별표 15)의 사유를 고친 뒤,
         같은 모순이 2판의 다른 별표 사유에도 있음을 확인함(2026. 12. 9.).
  자료 : data\draft2025.json 의 next[0](2판)만 고친다. 1판(tree)은 건드리지 아니한다.
  대상 : annexRef.gubun 이 「별표」 이고 legacyNo 의 번호와 annexRef.no 가 다른 노드 가운데
         사유가 아래 두 틀 가운데 하나에 맞는 것. 번호가 실제로 같은 것(별지 1, 2)과
         모순이 없는 것(「서식의 칸과 짜임은 현행과 같음」 만 적은 별표 28, 31)은 그대로 둔다.

    틀 ㉮ (그대로 이동한 별표)
       「번호도 그대로 둠」, 「별표 번호는 N으로 현행과 같음」, 번호 변경 문단 둘이 겹쳐 있음.
       개정 사유와 개정 내용을 별표 5 와 같은 글로 정리한다.
    틀 ㉯ (서식 이름을 고친 별표)
       「별표 번호는 N으로 현행과 같음」 과 「서식의 내용을 고침」 뒤에 「서식과 내용은
       달라지지 아니함」 이 두 번 붙어 있음. 번호 문장을 사실대로 하나로 적고
       「달라지지 아니함」 을 지운다.

  각 틀의 숫자(현행과 같다는 번호, 종전 번호, 새 번호)가 그 노드의 legacyNo, annexRef.no 와
  맞는지 확인한 뒤 고친다.

  실행
  python scripts\draft2025_rev2_annex_renum_reason.py            보기만 한다
  python scripts\draft2025_rev2_annex_renum_reason.py --write    자료에 적는다 (이미 적용되었으면 멈춤)
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "data", "draft2025.json")
WRITE = "--write" in sys.argv

RENUM = (r"\* \d+편 체계에 맞추어 별표의 차례를 본문에 처음 나오는 순서로 다시 매겼다 — "
         r"종전 별표 (?P<o1>\d+)[가이] 별표 (?P<n1>\d+)[가이] 됨\.\n"
         r"\* 서식과 내용은 달라지지 아니함\.\n\n"
         r"\* 차례를 다시 매기면서 자리가 옮겨졌다 — "
         r"현행 별표 (?P<o2>\d+)[가이] 이 개정안에서 별표 (?P<n2>\d+)[가이] 됨\.\n"
         r"\* 서식과 내용은 달라지지 아니함\.$")
PAT_A = re.compile(
    r"○ 개정 사유:\n\n\* 서식을 고치지 아니하고 그대로 이동\.\n\* 번호도 그대로 둠\.\n\n"
    r"○ 개정 내용:\n\n\* 별표 번호는 (?P<s>\d+)으로 현행과 같음\.\n"
    r"\* 서식은 현행의 것을 그대로 씀\.\n\n" + RENUM)
PAT_B = re.compile(
    r"\* 별표 번호는 (?P<s>\d+)으로 현행과 같음\.\n\* 서식의 내용을 고침\.\n\n" + RENUM)


def ga(n):
    """숫자 뒤 주격 조사: 끝자리 읽기가 받침 없이 끝나면(이, 사, 오, 구) 「가」."""
    return "가" if int(n) % 10 in (2, 4, 5, 9) else "이"


def new_a(old, new):
    return ("○ 개정 사유:\n\n* 서식을 고치지 아니하고 그대로 이동함.\n"
            "* 7편 체계에 맞추어 별표의 차례를 본문에 처음 나오는 순서로 다시 매김.\n\n"
            "○ 개정 내용:\n\n* 현행 별표 %s%s 이 개정안에서 별표 %s%s 됨.\n"
            "* 서식과 내용은 현행의 것을 그대로 씀." % (old, ga(old), new, ga(new)))


def new_b(old, new):
    return ("* 서식의 내용을 고침.\n"
            "* 7편 체계에 맞추어 별표의 차례를 본문에 처음 나오는 순서로 다시 매겨 "
            "현행 별표 %s%s 이 개정안에서 별표 %s%s 됨." % (old, ga(old), new, ga(new)))


def walk(ns):
    for x in ns:
        yield x
        yield from walk(x.get("children") or [])


def die(msg):
    print("멈춤:", msg)
    sys.exit(1)


def main():
    raw = io.open(SRC, encoding="utf-8").read()
    doc = json.loads(raw)
    if json.dumps(doc, ensure_ascii=False) != raw:
        die("draft2025.json 을 그대로 다시 쓸 수 없음(직렬화가 다름)")

    done = []
    left = []
    for x in walk(doc["next"][0]["tree"]):
        a = x.get("annexRef")
        if not a or a.get("gubun") != "별표":
            continue
        lg = re.fullmatch(r"별표 (\d+)", x.get("legacyNo") or "")
        if not lg or lg.group(1) == a["no"]:
            continue                      # 번호가 실제로 같은 별표는 그대로 둠
        old, new = lg.group(1), a["no"]
        r = x.get("reason") or ""
        for kind, pat, make in (("㉮", PAT_A, new_a), ("㉯", PAT_B, new_b)):
            m = pat.search(r)
            if not m:
                continue
            g = m.groupdict()
            if not (g["s"] == g["o1"] == g["o2"] == old and g["n1"] == g["n2"] == new):
                die("별표 %s(종전 %s) 사유의 숫자가 자료와 다름: %s" % (new, old, g))
            x["reason"] = r[:m.start()] + make(old, new)
            done.append((kind, old, new, x.get("title")))
            break
        else:
            if "번호도 그대로 둠" in r or re.search(r"별표 번호는 \d+으로 현행과 같음", r):
                left.append((old, new, x.get("title")))

    if left:
        die("틀에 맞지 않는 모순이 남음: %s" % left)
    if not done:
        die("고칠 사유가 없음(이미 적용되었음)")

    print("고친 별표 %d개 (㉮ %d, ㉯ %d)" % (len(done), sum(k == "㉮" for k, *_ in done),
                                            sum(k == "㉯" for k, *_ in done)))
    for kind, old, new, title in sorted(done, key=lambda t: int(t[2])):
        print("  %s 별표 %2s (종전 별표 %2s) %s" % (kind, new, old, title))

    if not WRITE:
        print("\n(보기만 함. 적으려면 --write)")
        return
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("\n적었음: data/draft2025.json")


if __name__ == "__main__":
    main()
