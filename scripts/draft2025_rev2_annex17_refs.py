# -*- coding: utf-8 -*-
"""개정안 2판 별표 17 표(t4316n)의 조 번호를 지금 2판 번호로 고친다 (2026-12-13).

준공 후 측량 조 신설과 드론레이저측량 조 8개 신설로 2판 조 번호가 밀렸으나
별표 17 표 개체에는 옛 번호가 남아 있었다.
  - 준공 후 측량(신설) 행의 근거   개정안 제142조      -> 개정안 제150조
  - 도로 현황측량(신설) 행의 성과   제153조제12항 각 호 -> 제161조제12항 각 호
  - 도로 현황측량(신설) 행의 근거   개정안 제153조      -> 개정안 제161조

1판 별표 17 표(t4316)는 건드리지 아니한다.
기본 실행은 보기만 한다. --write 로 적용. 이미 적용되었으면 멈춘다.
"""
import io, sys

PATH = "data/objects/reg01/t4316n.xml"
PAIRS = [
    ("개정안 제142조", "개정안 제150조"),
    ("제153조제12항 각 호", "제161조제12항 각 호"),
    ("개정안 제153조", "개정안 제161조"),
]


def main():
    write = "--write" in sys.argv
    s = io.open(PATH, encoding="utf-8").read()
    if all(n in s for _, n in PAIRS) and not any(o in s for o, _ in PAIRS):
        print("이미 적용됨")
        return
    for o, n in PAIRS:
        assert s.count(o) == 1, (o, s.count(o))
        s = s.replace(o, n)
        print(o, "->", n)
    if not write:
        print("(보기만 함. --write 로 적용)")
        return
    io.open(PATH, "w", encoding="utf-8", newline="").write(s)
    print("적용함")


if __name__ == "__main__":
    main()
