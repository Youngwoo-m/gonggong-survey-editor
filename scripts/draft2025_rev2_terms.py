# -*- coding: utf-8 -*-
r"""개정안 2판의 용어수정(안) 4건을 10개 조에 반영한다.

  계기 : 2026. 12. 9. 사용자 지시(용어수정안 편집기 반영). 검토 자료는
         07.연구진행\용어수정\용어수정_협의자료_20261209 와 같은 폴더의 용어수정안 신구대조표.
  자료 : data\draft2025.json 의 next[0](2판)만 고친다. 1판은 건드리지 아니한다.

  1. 검사점을 검증점으로 (제106조, 제153조). 제106조제2항에 「같은 규정의 검사점은
     이 규정의 검증점으로 본다」를 둔다. 검증점 정의 자리(제119조 유지 또는 총칙 이동)는
     협의 사항이라 이 스크립트는 정의 조를 건드리지 아니한다.
  2. 「공공측량수행자」를 제7조의 약칭 「수행자」로 (제226, 229, 231, 232, 237조).
  3. 「트랜싯트와」를 「트랜싯과」로 (제35조), 「GNSS측량기」를 「GNSS 측량기」로 (제161조).
  4. 「레스터데이터」를 「래스터데이터」로 (제110조). 유지 조였으므로 수정으로 바꾼다.

  각 조의 사유 「개정 내용」 끝에 한 줄을 더한다.

  실행
  python scripts\draft2025_rev2_terms.py            보기만 한다
  python scripts\draft2025_rev2_terms.py --write    자료에 적는다 (이미 적용되었으면 멈춤)
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "draft2025.json")
DAY = "(2026-12-09)"

W_V = "* 「검사점」을 제119조가 정의한 「검증점」으로 고침 —— 같은 점을 제4편과 다르게 부르던 것을 맞춤 " + DAY + "."
W_S = "* 「공공측량수행자」를 제7조제1항의 약칭 「수행자」로 고침 " + DAY + "."

# (id, 조, [(본문 옛 글, 새 글)], [(사유 옛 글, 새 글)], 개정 내용에 더할 줄)
EDITS = [
    ("def-2-2", 35, [("트랜싯트와", "트랜싯과")], [],
     "* 제2호의 「트랜싯트」를 별표 20, 별표 21과 같이 「트랜싯」으로 고침 " + DAY + "."),
    ("n3-4-3", 106,
     [("② 지상기준점과 검사점의 배치, 수량 및 정확도 검증은 「무인비행장치 측량 작업규정」에서 정하는 바에 따른다.",
       "② 지상기준점과 검증점의 배치, 수량 및 정확도 검증은 「무인비행장치 측량 작업규정」에서 정하는 바에 따른다. "
       "이 경우 같은 규정의 검사점은 이 규정의 검증점으로 본다."),
      ("3. 지상기준점과 검사점의 성과", "3. 지상기준점과 검증점의 성과"),
      ("4. 검사점에 따른 정확도 검증 결과", "4. 검증점에 따른 정확도 검증 결과")],
     [("원시 사진, 외부표정요소, 검사점 검증 결과처럼", "원시 사진, 외부표정요소, 검증점 검증 결과처럼"),
      ("(원시 사진, 외부표정요소, 검사점 검증 결과)", "(원시 사진, 외부표정요소, 검증점 검증 결과)")],
     W_V[:-1] + " 「무인비행장치 측량 작업규정」의 검사점은 이 규정의 검증점으로 본다는 문장을 제2항에 둠(별표 36 제2호와 같은 방식)."),
    ("a95", 110, [("레스터데이터", "래스터데이터")],
     [("* 이 조문에는 연구 검토와 검토의견에서 지적된 것이 없음.",
       "* 제6항의 「레스터데이터」는 「래스터데이터」의 오기임. 바로 뒤 제111조의 같은 말은 이미 고쳤음."),
      ("* 현행 조문에 고칠 것이 없어 문언을 그대로 둠.\n", "* 잘못 적힌 말을 바로잡음.\n"),
      ("* 본문은 현행과 같음.", "* 제6항의 「레스터데이터」를 「래스터데이터」로 고침 " + DAY + ".")],
     None),
    ("a-road-survey", 153,
     [("2. 기준점 확인 및 검사점 설치", "2. 기준점 확인 및 검증점 설치"),
      ("3. 기준점 및 검사점: 1킬로미터당", "3. 기준점 및 검증점: 1킬로미터당")], [],
     "* 제3항제2호와 제4항제3호의 「검사점」을 제119조가 정의한 「검증점」으로 고침 " + DAY + "."),
    ("a135", 161, [("GNSS측량기", "GNSS 측량기")], [],
     "* 제4항의 「GNSS측량기」를 다른 조와 같이 「GNSS 측량기」로 띄어 씀 " + DAY + "."),
    ("def-231569", 226, [("공공측량수행자가 측량기술자", "수행자가 측량기술자")], [], W_S),
    ("n6-1-4", 229, [("① 공공측량수행자는", "① 수행자는")], [], W_S),
    ("n6-1-7", 231, [("⑧ 공공측량수행자는", "⑧ 수행자는")], [], W_S),
    ("n6-2-1", 232, [("④ 공공측량수행자는", "④ 수행자는")], [], W_S),
    ("n6-3-1", 237, [("① 공공측량수행자는", "① 수행자는")], [], W_S),
]


def find(ns, i):
    for n in ns:
        if n.get("id") == i:
            return n
        r = find(n.get("children") or [], i)
        if r:
            return r


def add_to_content(reason, line):
    """사유의 「○ 개정 내용:」 도막 끝에 한 줄을 더한다."""
    k = reason.index("○ 개정 내용:")
    m = re.search(r"\n\n○ ", reason[k + 1:])
    end = k + 1 + m.start() if m else len(reason.rstrip("\n"))
    head, tail = reason[:end].rstrip("\n"), reason[end:]
    return head + "\n" + line + tail


def main():
    write = "--write" in sys.argv
    doc = json.load(io.open(PATH, encoding="utf-8"))
    tree = doc["next"][0]["tree"]
    nodes = []
    for nid, no, body_rep, why_rep, line in EDITS:
        n = find(tree, nid)
        assert n and n.get("no") == no, "제%d조 노드(%s)를 찾지 못함" % (no, nid)
        nodes.append(n)
    if all(new in n["body"] for n, e in zip(nodes, EDITS) for _o, new in e[2][:1]):
        print("멈춤: 이미 적용되었음")
        return
    for n, (nid, no, body_rep, why_rep, line) in zip(nodes, EDITS):
        body, reason = n["body"], n.get("reason") or ""
        for old, new in body_rep:
            assert body.count(old) == 1, "제%d조 본문: %s (%d곳)" % (no, old, body.count(old))
            body = body.replace(old, new)
        for old, new in why_rep:
            assert reason.count(old) == 1, "제%d조 사유: %s (%d곳)" % (no, old, reason.count(old))
            reason = reason.replace(old, new)
        if line:
            reason = add_to_content(reason, line)
        n["body"], n["reason"] = body, reason
        if n.get("status") == "유지":
            n["status"] = "수정"
            n["changeKind"] = "용어"
        print("제%d조 %s [%s] 본문 %d곳, 사유 %d곳%s" % (
            no, n["title"], n["status"], len(body_rep), len(why_rep), ", 개정 내용 1줄" if line else ""))
    left = []
    for n in nodes:
        for w in ("공공측량수행자", "트랜싯트", "GNSS측량기", "레스터데이터"):
            if w in n["body"]:
                left.append((n["no"], w))
        if n["no"] in (106, 153) and "검사점" in n["body"].replace("같은 규정의 검사점", ""):
            left.append((n["no"], "검사점"))
    assert not left, left
    if write:
        io.open(PATH, "w", encoding="utf-8", newline="\n").write(json.dumps(doc, ensure_ascii=False))
        print("적었음:", PATH)
    else:
        print("(보기만 함. --write 로 적용)")


if __name__ == "__main__":
    main()
