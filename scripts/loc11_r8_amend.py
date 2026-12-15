# -*- coding: utf-8 -*-
"""작업규정의 준칙(loc11)을 令和8년 12월 3일 일부개정으로 올린다.

국토지리원 고시 이력(전문 PDF 앞머리)에 다음 줄이 더해졌다.

  一部改正  令和8年12月3日  国土交通省告示 第1392号

측량법 일부개정(令和8년 12월)에 따라 측량법에 근거한 절차를 정한 제6조만 전부개정되었고,
국토지리원은 「作業方法に変更はありません」이라고 밝혔다. 조 번호와 편장 구성은 그대로다.
신구대조표도 제1편 총칙 한 편만 올라와 있고, 그 안에서 코멘트 칸에 「全部改正」이 붙은 조는
제6조 하나다.

제6조의 바뀐 곳은 셋이다.

  1. 준용 목록에서 「法第１４条第１項、同条第２項（実施の公示）」를 뺌
  2. 「法第３６条（計画書についての助言）」를 「法第３６条第１項」으로 고침
  3. 「法第３６条の２第１項、同条第２項（実施の公示）」를 더함

곧 공공측량 실시의 공시 근거가 측량법 제14조 준용에서 제36조의2로 옮겨진 것이다.

전문(715조)을 다시 읽지 아니한다. genintl_junsoku.py 는 전문을 PDF 에서 새로 만들므로
돌리면 조 715개의 우리말 대역과 그 뒤에 손본 것이 사라진다. 이 스크립트는 제6조 한 조와
서지만 제자리에서 고친다.

표 개체(data/objects/loc11)는 표가 있는 조만 담는데 제6조에는 표가 없으므로 손대지 아니한다.

출처: https://www.gsi.go.jp/gijyutukanri/gijyutukanri41018.html (2026. 12. 15. 확인)
      作業規程の準則(全文) 및 제1편 총칙 신구대조표

사용:  python scripts/loc11_r8_amend.py            ← 보기만 함
       python scripts/loc11_r8_amend.py --write    ← 적용
"""
import io, json, os, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOC = os.path.join(ROOT, "data", "loc11.json")
LIB = os.path.join(ROOT, "data", "library.json")
WRITE = "--write" in sys.argv

OLD_JA = (
    "計画機関は、法第３９条において読み替えて準用する法第１４条第１項、同条第２項（実施の公示）、"
    "法第２１条（永久標識及び一時標識に関する通知）及び法第２６条（測量標の使用）並びに"
    "法第３０条第１項（測量成果の使用）、法第３６条（計画書についての助言）、"
    "法第３７条（公共測量の表示等）及び法第４０条第１項（測量成果の提出）等の規定による"
    "手続を適切に行わなければならない。"
)
NEW_JA = (
    "計画機関は、法第３９条において読み替えて準用する法第２１条（永久標識及び一時標識に関する通知）"
    "及び法第２６条（測量標の使用）並びに法第３０条第１項（測量成果の使用）、"
    "法第３６条第１項（計画書についての助言）、法第３６条の２第１項、同条第２項（実施の公示）、"
    "法第３７条（公共測量の表示等）及び法第４０条第１項（測量成果の提出）等の規定による"
    "手続を適切に行わなければならない。"
)
OLD_KO = (
    "계획기관은 법 제39조에서 고쳐 준용하는 법 제14조제1항 및 같은 조 제2항(실시의 공시), "
    "법 제21조(영구표지 및 일시표지에 관한 통지), 법 제26조(측량표의 사용), "
    "법 제30조제1항(측량성과의 사용), 법 제36조(계획서에 대한 조언), "
    "법 제37조(공공측량의 표시 등) 및 법 제40조제1항(측량성과의 제출) 등의 규정에 따른 "
    "절차를 적절히 이행하여야 한다."
)
NEW_KO = (
    "계획기관은 법 제39조에서 고쳐 준용하는 법 제21조(영구표지 및 일시표지에 관한 통지) 및 "
    "법 제26조(측량표의 사용), 법 제30조제1항(측량성과의 사용), "
    "법 제36조제1항(계획서에 대한 조언), 법 제36조의2제1항 및 같은 조 제2항(실시의 공시), "
    "법 제37조(공공측량의 표시 등) 및 법 제40조제1항(측량성과의 제출) 등의 규정에 따른 "
    "절차를 적절히 이행하여야 한다."
)

NEW_NAME = "作業規程の準則 (일본 국토지리원 2026)"
OLD_NAME = "作業規程の準則 (일본 국토지리원 2025)"
NEW_NO = "국토교통성고시 제413호 (최종 일부개정 2026. 12. 3. 제1392호)"
NEW_EFF = "2026"
AMENDED = [
    {"date": "2008-03-31", "kind": "전부개정", "no": "국토교통성고시 제413호"},
    {"date": "2011-03-31", "kind": "일부개정", "no": "국토교통성고시 제334호"},
    {"date": "2013-03-29", "kind": "일부개정", "no": "국토교통성고시 제286호"},
    {"date": "2016-03-31", "kind": "일부개정", "no": "국토교통성고시 제565호"},
    {"date": "2020-03-31", "kind": "일부개정", "no": "국토교통성고시 제461호"},
    {"date": "2023-03-31", "kind": "일부개정", "no": "국토교통성고시 제250호"},
    {"date": "2025-03-31", "kind": "일부개정", "no": "국토교통성고시 제240호"},
    {"date": "2026-12-03", "kind": "일부개정", "no": "국토교통성고시 제1392호",
     "note": "측량법 일부개정에 따른 제6조(측량법에 따른 절차) 전부개정. 작업방법 변경 없음"},
]


def save(path, obj):
    """저장소에 담긴 형식 그대로 쓴다 — loc 자료는 한 줄, library.json 은 들여쓰기 1."""
    indent = None if os.path.basename(path).startswith("loc") else 1
    json.dump(obj, io.open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=indent)


def walk(tree, out=None):
    out = [] if out is None else out
    for x in tree:
        out.append(x)
        walk(x.get("children") or [], out)
    return out


NEW_DOC = "data/원문/loc11/00_作業規程の準則_전문_2026.pdf"
OLD_DOC = "data/원문/loc11/00_作業規程の準則_전문.pdf"


def stage_doc(loc, lib):
    """2026년 전문 PDF 를 서지가 가리키게 한다. 2025년 전문은 지우지 아니하고 목록에 남긴다."""
    if loc.get("docFile") == NEW_DOC:
        print("[원문] 이미 2026년 전문을 가리키고 있음.")
        return False
    if not os.path.exists(os.path.join(ROOT, NEW_DOC.replace("/", os.sep))):
        print("[원문] %s 가 없어 건너뜀." % NEW_DOC)
        return False
    print("[원문] docFile  %s  ->  %s" % (loc.get("docFile"), NEW_DOC))
    if not WRITE:
        return False
    for obj in (loc, lib):
        obj["docFile"] = NEW_DOC
        files = list(obj.get("docFiles") or [])
        if NEW_DOC not in files:
            files.insert(0, NEW_DOC)
        if OLD_DOC not in files:
            files.append(OLD_DOC)
        obj["docFiles"] = files
    return True


def main():
    loc = json.load(io.open(LOC, encoding="utf-8"))
    lib = json.load(io.open(LIB, encoding="utf-8"))
    ent0 = [r for r in lib["regulations"] if r.get("id") == "loc11"]
    if len(ent0) != 1:
        sys.exit("library.json 의 loc11 항목을 하나로 찾지 못함")

    if stage_doc(loc, ent0[0]):
        save(LOC, loc)
        save(LIB, lib)
        print("[원문] 적용하였음.\n")
        loc = json.load(io.open(LOC, encoding="utf-8"))
        lib = json.load(io.open(LIB, encoding="utf-8"))

    hits = [x for x in walk(loc["tree"]) if x.get("level") == "조" and str(x.get("no")) == "6"]
    if len(hits) != 1:
        sys.exit("제6조를 하나로 찾지 못함: %d개" % len(hits))
    a6 = hits[0]

    if a6.get("body") == NEW_JA and loc.get("effective") == NEW_EFF:
        print("이미 적용되어 있음. 고칠 것 없음.")
        return
    if a6.get("body") != OLD_JA:
        sys.exit("제6조 본문이 2025년판과 다름. 손으로 확인할 것.\n현재: %s" % str(a6.get("body"))[:120])
    if a6.get("transBody") != OLD_KO:
        sys.exit("제6조 대역이 예상과 다름. 손으로 확인할 것.\n현재: %s" % str(a6.get("transBody"))[:120])

    print("[제6조] %s" % a6.get("title"))
    print("  원문  2025 : %s" % OLD_JA[:70])
    print("  원문  2026 : %s" % NEW_JA[:70])
    print("  대역  2025 : %s" % OLD_KO[:70])
    print("  대역  2026 : %s" % NEW_KO[:70])
    print("[서지] name     %s  ->  %s" % (loc.get("name"), NEW_NAME))
    print("       effective %s  ->  %s" % (loc.get("effective"), NEW_EFF))
    print("       no        %s  ->  %s" % (loc.get("no"), NEW_NO))
    print("       amended   없음  ->  %d건" % len(AMENDED))

    ent = [r for r in lib["regulations"] if r.get("id") == "loc11"]
    if len(ent) != 1:
        sys.exit("library.json 의 loc11 항목을 하나로 찾지 못함")
    ent = ent[0]
    if ent.get("name") != OLD_NAME:
        sys.exit("library.json 의 loc11 이름이 예상과 다름: %s" % ent.get("name"))
    print("[서고] library.json 의 loc11 이름과 effective, no 를 같이 고침")

    if not WRITE:
        print("\n보기만 하였음. 적용하려면 --write 를 붙일 것.")
        return

    a6["body"] = NEW_JA
    a6["origBody"] = NEW_JA
    a6["transBody"] = NEW_KO
    loc["name"] = NEW_NAME
    loc["effective"] = NEW_EFF
    loc["no"] = NEW_NO
    loc["amended"] = AMENDED
    ent["name"] = NEW_NAME
    ent["effective"] = NEW_EFF
    ent["no"] = NEW_NO

    save(LOC, loc)
    save(LIB, lib)
    print("\n적용하였음: data/loc11.json, data/library.json")


main()
