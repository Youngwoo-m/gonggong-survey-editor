# -*- coding: utf-8 -*-
"""개정안 2판(next[0]) 제87조(성과 등의 정리)의 개정 내용을 삭제 사유 규칙에 맞춘다 (2026. 12. 14.).

규칙(루트 CLAUDE.md, 2026. 12. 14.): 삭제하는 조, 항, 호도 개정 사유에 삭제 이유를 적고,
내용을 이어받는 조문이 있으면 개정 내용에 밝힌다.
  - 제1항에서 뺀 호 4개(작업계획서, 점의 조서, 성과표, 그 밖의 자료 및 메타데이터)의 삭제 이유와
    이어받는 조문(제17조제3항)을 밝힘
  - 개정안 제2항이 현행 제1항 단서를 이어받았음을 밝힘
  - 현행 제2항과 제3항의 삭제 이유와 이어받는 조문(제17조제6항, 제7항, 제18조제1항, 제3항)을 항마다 적음
본문과 상태는 바꾸지 아니한다.
python scripts/draft2025_rev2_art87_delreason.py [--src 파일] [--out 파일] [--write]
기본 실행은 보기만 한다. 이미 적용되었으면 멈춘다.
"""
import io, json, sys

sys.stdout.reconfigure(encoding="utf-8")


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


SRC = arg("--src", "data/draft2025.json")
OUT = arg("--out", "data/draft2025.json")
WRITE = "--write" in sys.argv or "--out" in sys.argv

OLD = ("* 공통 구성에 있는 작업계획서, 점의 조서, 성과표, 메타데이터를 빼고 네트워크 RTK 에만 있는 세 가지를 남겨 "
       "제17조의 성과패키지에 함께 담게 함 (2026. 12. 14.).\n"
       "* 현행 제2항(표준양식)과 제3항(전자파일 제출)은 제17조제6항, 제7항과 제18조로 갈음하여 뺌 (2026. 12. 14.).")
NEW = ("* 제1항은 현행 제1항 각 호 가운데 작업계획서(제1호), 점의 조서(제2호), 성과표(제5호), 그 밖의 자료 및 "
       "메타데이터(제7호)를 삭제함. 모든 측량에 공통인 성과패키지 구성으로 제17조제3항이 정하여 겹치기 때문이며, "
       "이 내용은 제17조제3항이 이어받음. 네트워크 RTK 에만 있는 세 가지를 남겨 제17조의 성과패키지에 함께 담게 함 (2026. 12. 14.).\n"
       "* 제2항은 현행 제1항 단서(시행자가 지시 또는 승인한 경우 일부 생략, 변경)를 이어받아 따로 항으로 둠 (2026. 12. 14.).\n"
       "* 현행 제2항(성과표 및 성과수치데이터의 표준양식 정리)은 삭제함. 제17조제7항과 제18조제3항이 별표 18의 표준 규격"
       "(폴더 구조, 파일명 규칙, 메타데이터 필수 항목)으로 정리 방식을 정하여 겹치기 때문이며, 이 내용은 제17조제7항과 "
       "제18조제3항이 이어받음 (2026. 12. 14.).\n"
       "* 현행 제3항(관측자료 등의 전자파일 제출)은 삭제함. 제17조제6항과 제18조제1항이 성과를 전자적 방식으로 제출하도록 "
       "정하여 겹치기 때문이며, 이 내용은 제17조제6항과 제18조제1항이 이어받음 (2026. 12. 14.).")


def walk(ns):
    for n in ns:
        yield n
        yield from walk(n.get("children") or [])


def main():
    doc = json.load(io.open(SRC, encoding="utf-8"))
    hit = [n for n in walk(doc["next"][0]["tree"])
           if n.get("level") == "조" and n.get("no") == 87 and n.get("title") == "성과 등의 정리"
           and n.get("status") != "삭제" and not n.get("isDeleted")]
    assert len(hit) == 1, len(hit)
    a = hit[0]
    r = a["reason"]
    if NEW in r:
        raise SystemExit("이미 적용됨, 멈춤")
    assert r.count(OLD) == 1, r.count(OLD)
    a["reason"] = r.replace(OLD, NEW)
    print("제87조 개정 내용 고침")
    print(NEW)
    if WRITE:
        io.open(OUT, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
        print("썼음:", OUT)
    else:
        print("(보기만 함. --write 로 적용)")


main()
