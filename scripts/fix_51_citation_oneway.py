# -*- coding: utf-8 -*-
"""편도관측 인용 「제51조제2항제1호나목」을 「제51조제1호나목」으로 고친다.

개정안 2판 제51조(공공수준점측량 관측)는 항이 없고 각 호(1. 직접수준점측량)로만 되어 있음.
641ecfa 와 97d6cb1 이 넣은 제49조제3항 주, 제49조 사유, 별표 3 사유(draft2025.json)와
성과심사 규정 개정안(draft_simsa.json)의 인용이 없는 항을 가리키므로 바로잡음.
기본 실행은 보기만 하고, --write 로 적용함. 고칠 곳이 없으면 멈춤.

python scripts/fix_51_citation_oneway.py [--write]
"""
import io, os, sys
sys.stdout.reconfigure(encoding="utf-8")
PROTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD, NEW = "제51조제2항제1호나목", "제51조제1호나목"
files = [os.path.join(PROTO, "data", f) for f in ("draft2025.json", "draft_simsa.json")]
total = 0
texts = {}
for p in files:
    t = io.open(p, encoding="utf-8", newline="").read()
    n = t.count(OLD)
    print(os.path.basename(p), n)
    total += n
    texts[p] = t
if total == 0:
    sys.exit("이미 적용됨")
if "--write" in sys.argv:
    for p, t in texts.items():
        if OLD in t:
            io.open(p, "w", encoding="utf-8", newline="").write(t.replace(OLD, NEW))
    print("적용함", total)
else:
    print("보기만 함. --write 로 적용")
