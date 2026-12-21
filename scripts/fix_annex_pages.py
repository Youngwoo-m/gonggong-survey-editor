# -*- coding: utf-8 -*-
"""본문 글로 지은 별표ㆍ별지(annexRef.gen)의 쪽수를 PDF 실제 쪽수에 맞춘다.

gen_annex_files.py 가 한글 이름의 쪽수를 받지 못해 1쪽으로 적은 것을 바로잡는다.
원인은 hwprender 가 PowerShell 출력(cp949)을 utf-8 로 푼 데 있었다 (2026-12-21 고침).

사용:
  python scripts/fix_annex_pages.py           보기만
  python scripts/fix_annex_pages.py --write   적용
"""
import io, json, os, sys

import pypdf

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
FILES = ["draft2025.json", "draft_simsa.json", "draft_uav.json"]


def nodes(t):
    st = list(t)
    while st:
        n = st.pop()
        st += n.get("children") or []
        yield n


write = "--write" in sys.argv
total = 0
for f in FILES:
    path = os.path.join("data", f)
    raw = io.open(path, encoding="utf-8").read()
    doc = json.loads(raw)
    if json.dumps(doc, ensure_ascii=False) != raw:
        sys.exit("%s 의 서식이 되쓰기와 맞지 아니하여 멈춤" % f)
    trees = [doc["tree"]] + [r["tree"] for r in doc.get("next") or []]
    n = 0
    for ti, t in enumerate(trees):
        for node in nodes(t):
            a = node.get("annexRef")
            if not (a and a.get("gen") and a.get("pdf") and os.path.exists(a["pdf"])):
                continue
            real = len(pypdf.PdfReader(a["pdf"]).pages)
            if real != a.get("pages"):
                print("   %s 트리%d %s  %s쪽을 %d쪽으로" % (f, ti, a["pdf"], a.get("pages"), real))
                a["pages"] = real
                n += 1
    total += n
    if n and write:
        io.open(path, "w", encoding="utf-8", newline="\n").write(
            json.dumps(doc, ensure_ascii=False))
        print("   %s — %d건 고쳐 적음" % (f, n))
if not total:
    print("이미 적용되어 있음 — 고칠 쪽수가 없음")
elif not write:
    print("보기만 함 — %d건. 적용하려면 --write" % total)
