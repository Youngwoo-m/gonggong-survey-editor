# -*- coding: utf-8 -*-
"""개정안 2판(next[0]) 네트워크 RTK 관련 삭제 사유의 빈 곳을 채운다 (2026. 12. 14.).

규칙(루트 CLAUDE.md, 2026. 12. 14.): 삭제하는 조, 항, 호도 개정 사유에 삭제 이유를 적고,
내용을 이어받는 조문이 있으면 개정 내용에 밝힌다.
  - 제75조(현행 제199조): 삭제한 현행 제1항(선점 정의)을 이어받는 조문(제29조제2호)을 밝힘
  - 제169조(현행 제116조): 삭제한 현행 제1항(수심측량 정의)을 이어받는 조문(제145조제3호)을 밝힘
  - 삭제 묶음의 현행 제193조: 제1호 괄호 안의 「고정점」 뜻과 약칭 「네트워크 RTK」의 처리를 적음
본문과 상태는 바꾸지 아니한다.
python scripts/draft2025_rev2_nrtk_delreason.py [--src 파일] [--out 파일] [--write]
기본 실행은 보기만 한다. 이미 적용되었으면 멈춘다.
"""
import io, json, sys

sys.stdout.reconfigure(encoding="utf-8")


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


SRC = arg("--src", "data/draft2025.json")
OUT = arg("--out", "data/draft2025.json")
WRITE = "--write" in sys.argv or "--out" in sys.argv

EDITS = {
    # (조 번호, legacyNo, 삭제 여부): (OLD, NEW)
    (75, "제199조", False): (
        "* 용어 정의(선점)를 「정의」 조문으로 이동.",
        "* 현행 제1항(선점의 정의)은 삭제함. 용어의 뜻은 편의 정의 조문에 모아 두기 때문이며, "
        "이 내용은 제29조제2호가 이어받음 (2026. 12. 14.).",
    ),
    (169, "제116조", False): (
        "* 용어 정의(수심측량)를 「정의」 조문으로 이동.",
        "* 현행 제1항(수심측량의 정의)은 삭제함. 용어의 뜻은 장의 정의 조문에 모아 두기 때문이며, "
        "이 내용은 제145조제3호가 이어받음 (2026. 12. 14.).",
    ),
    (295, "제193조", True): (
        "* 「1 epoch」는 본문에서 쓰이지 아니하여 옮기지 아니함(제69조 사유).",
        "* 「1 epoch」는 본문에서 쓰이지 아니하여 옮기지 아니함(제69조 사유).\n"
        "* 제1호 괄호 안의 「고정점」 뜻은 옮기지 아니함. 제73조제2항, 제83조제1항에 남은 「고정점」의 "
        "처리는 협의 중임 (2026. 12. 14.).\n"
        "* 제1호 끝의 약칭 「네트워크 RTK」는 옮기지 아니하고, 약칭을 쓰던 제71조제3항을 「네트워크 RTK 측량」으로 "
        "고침 (2026. 12. 14.).",
    ),
}


# 2026. 12. 14. 첫 적용 때의 긴 문구. 신구대조표 한 쪽을 넘겨 줄였으므로 이것도 새 문구로 바꾼다
PREV_295 = (
    "* 「1 epoch」는 본문에서 쓰이지 아니하여 옮기지 아니함(제69조 사유).\n"
    "* 제1호 괄호 안의 「고정점(국토지리정보원에서 운영 중인 상시관측소)」의 뜻은 옮기지 아니함. "
    "제73조제2항과 제83조제1항에 남은 「고정점」은 「상시관측소(위성기준점)」로 고치거나 제69조에 "
    "뜻을 한 호로 두는 방안을 협의 중임 (2026. 12. 14.).\n"
    "* 제1호 끝의 약칭 「네트워크 RTK」(「이하 \"네트워크 RTK\"라 한다」)는 옮기지 아니함. "
    "약칭을 쓰던 제71조제3항은 「네트워크 RTK 측량」으로 고침 (2026. 12. 14.).")


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    nodes = list(walk(doc["next"][0]["tree"]))
    done = 0
    for (no, legacy, deleted), (old, new) in EDITS.items():
        hit = [n for n in nodes if n.get("level") == "조" and n.get("no") == no
               and n.get("legacyNo") == legacy and bool(n.get("isDeleted")) == deleted]
        assert len(hit) == 1, (no, len(hit))
        r = hit[0]["reason"]
        if new in r:
            print(f"제{no}조 이미 적용됨, 건너뜀")
            done += 1
            continue
        if no == 295 and r.count(PREV_295) == 1:
            old = PREV_295
        assert r.count(old) == 1, (no, r.count(old))
        hit[0]["reason"] = r.replace(old, new)
        print(f"제{no}조({legacy}) 개정 내용 고침\n{new}\n")
    if done == len(EDITS):
        raise SystemExit("모두 이미 적용됨, 멈춤")
    if WRITE:
        io.open(OUT, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
        print("썼음:", OUT)
    else:
        print("(보기만 함. --write 로 적용)")


main()
