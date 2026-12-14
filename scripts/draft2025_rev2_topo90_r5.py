# -*- coding: utf-8 -*-
r"""개정안 버전 2 제90조 사유의 인용 조문 서술을 드론레이저측량 정비(eca1ad1)에 맞춘다(2026. 12. 14.).

  eca1ad1 에서 제131조제4항 단서, 제5항(제90조에 따라 95% 정확도와 최대오차로 판정),
  별표 58 제3호와 제4호, 비고 3 을 고쳤으므로 제90조 사유의 「문구를 고치지 아니하며」와
  「지표가 다름, 맞추어야 함」 두 줄을 고친다. 본문과 표는 그대로임.

  python scripts\draft2025_rev2_topo90_r5.py            보기만
  python scripts\draft2025_rev2_topo90_r5.py --write    적용 (이미 적용되었으면 멈춤)
  --file <경로>  다른 draft2025.json 사본에 적용(커밋용)
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "draft2025.json")
if "--file" in sys.argv:
    SRC = sys.argv[sys.argv.index("--file") + 1]
WRITE = "--write" in sys.argv

OLD = ("* 제90조를 인용하는 제106조제1항, 제131조제5항, 제150조제2항, 제215조제3항제3호와 별표 58 비고 3은 문구를 고치지 아니하며, 적용 값만 이 표의 값으로 바뀜.\n"
       "* 다만 별표 58의 표 3호와 4호(지형도 용도)는 평균제곱근오차 칸에 「제90조에 따름」을 두므로, 이 조의 95% 절대정확도, 최대오차와 지표가 다름. 드론레이저측량 과제에서 판정 방법을 맞추어야 함.")
NEW = ("* 제90조를 인용하는 제106조제1항, 제150조제2항, 제215조제3항제3호는 문구를 고치지 아니하며, 적용 값만 이 표의 값으로 바뀜.\n"
       "* 제131조제5항과 별표 58 제3호, 제4호, 비고 3(드론레이저측량의 지형도 용도)은 평균제곱근오차 값이 아니라 이 조에 따라 95퍼센트 신뢰수준으로 환산한 정확도와 최대오차로 판정하도록 드론레이저측량 과제에서 함께 고침(2026. 12. 14.).")


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    node = next(n for n in walk(doc["next"][0]["tree"]) if n.get("level") == "조" and n.get("no") == 90)
    if NEW in node["reason"]:
        raise SystemExit("이미 적용되어 있습니다 —— 멈춥니다.")
    assert node["reason"].count(OLD) == 1
    print("고칠 곳: 사유 개정 내용 끝 두 줄")
    if not WRITE:
        print("보기만 한 것임. 적용하려면 --write 를 붙일 것.")
        return
    node["reason"] = node["reason"].replace(OLD, NEW)
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("고쳤습니다:", SRC)


if __name__ == "__main__":
    main()
