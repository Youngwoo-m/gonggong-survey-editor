# -*- coding: utf-8 -*-
r"""별표와 별지의 서식 원본 칸(annexRef.formSrc)에서 없는 .hwp 길을 지운다 (2026. 12. 11.).

  원본을 모두 .hwpx 로 바꾸어 data/annex/form/work/ 에는 같은 이름의 .hwpx 와 .pdf 만 있고,
  .hwp 는 저장소에 들어온 적이 없다. 같은 칸에 .hwpx 길이 있고 그 파일이 있을 때에만 지운다.
  작업규정(draft2025.json), 성과심사 규정(draft_simsa.json), 무인비행장치 규정(draft_uav.json)의
  모든 버전(doc["tree"]와 doc["next"][*]["tree"])을 고친다.

  python scripts\drafts_formsrc_hwp_paths.py            보기만
  python scripts\drafts_formsrc_hwp_paths.py --write    적용 (이미 적용되었으면 멈춤)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRCS = [os.path.join(ROOT, "data", f) for f in ("draft2025.json", "draft_simsa.json", "draft_uav.json")]
WRITE = "--write" in sys.argv


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def fix(src):
    doc = json.load(io.open(src, encoding="utf-8"))
    trees = [("기본", doc.get("tree") or [])] + [("next%d" % i, x.get("tree") or [])
                                              for i, x in enumerate(doc.get("next") or [])]
    hits = []
    for name, t in trees:
        for n in walk(t):
            fs = (n.get("annexRef") or {}).get("formSrc") or {}
            p, q = fs.get("hwp"), fs.get("hwpx")
            if p and not os.path.exists(os.path.join(ROOT, p)) and q and os.path.exists(os.path.join(ROOT, q)):
                hits.append((os.path.basename(src), name, n["annexRef"].get("gubun"), n["annexRef"].get("no"), p))
                del fs["hwp"]
    return doc, hits


def main():
    done = []
    for src in SRCS:
        doc, hits = fix(src)
        for h in hits:
            print("%s %s %s %s  지움: %s" % h)
        if hits:
            done.append((src, doc, len(hits)))
    if not done:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    print("모두 %d건" % sum(d[2] for d in done))
    if not WRITE:
        print("적용하려면 --write 를 붙이십시오.")
        return
    for src, doc, _ in done:
        io.open(src, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("적용함.")


if __name__ == "__main__":
    main()
