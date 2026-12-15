"""개정안 버전 2(next[0]) 개정 사유의 「버전 2」, 「2판」 표기를 검토자료 표기로 고친다 (2026. 12. 15. 사용자 지시).

발주처 검토자료에는 「개정안 버전 2」 대신 「개정안」으로 쓰고, 편집기 내부 사정(표 개체 번호, 1판의 표)은 적지 아니한다.
- 「개정안 버전 2 」는 「개정안 」으로 고친다.
- 지금 조문을 가리키는 「버전 2 제N조」는 「개정안 제N조」로 고친다.
- 이 조를 넣기 전 상태를 가리키는 「버전 2」는 「앞선 개정안」으로 고친다.
- 「[2판 추가 사유 (...)]」 머리는 「[추가 사유 (...)]」로 고친다.
- 표 개체 번호와 1판의 표를 적은 문장은 지우거나 내용만 남긴다.

python scripts/draft2025_rev2_version_label.py            # 보기만 함
python scripts/draft2025_rev2_version_label.py --write    # 적용
"""
import io, json, re, sys
sys.stdout.reconfigure(encoding="utf-8")

SRC = "data/draft2025.json"
WRITE = "--write" in sys.argv

# (노드 id, 옛 문구, 새 문구). 옛 문구는 그 노드 사유에 한 번만 있어야 함
EDITS = [
    ("a70", "* 버전 2의 제2항(평균제곱근오차로", "* 앞선 개정안의 제2항(평균제곱근오차로"),
    ("dlsm-plan", "* 버전 2 제3장에 계획 조문이 없어", "* 앞선 개정안의 제3장에 계획 조문이 없어"),
    ("dlsm-gcp", "* 버전 2는 검증점만 정의하고", "* 앞선 개정안은 검증점만 정의하고"),
    ("dlsm-density", "* 버전 2 제125조제4항은 통칙 등급에서", "* 개정안 제125조제4항은 통칙 등급에서"),
    ("dlsm-accuracy", "* 버전 2 제125조제4항은 산정 방법과", "* 개정안 제125조제4항은 산정 방법과"),
    ("dlsm-product", "제2호는 버전 2 표기(「위치와 자세 자료」)에 맞춤", "제2호는 개정안의 표기(「위치와 자세 자료」)에 맞춤"),
    ("nanx-별표-dlsm", "* 버전 2와 하위 규정 어디에도", "* 앞선 개정안과 하위 규정 어디에도"),
    ("nanx-별표-dlsm", "* 1호 전체 점 밀도: 버전 2 제121조제2항", "* 1호 전체 점 밀도: 개정안 제121조제2항"),
    ("nanx-별표-dlsm", "정확도는 버전 2 제90조", "정확도는 개정안 제90조"),
    ("n6-2-1",
     "* 제2항과 제5항의 표를 2판 전용 개체(t4304n, t4305n)로 나누어 환경 이름을 본문의 「도심과 주거」, 「도로와 교통」 등과 맞추고 셀의 가운데점을 풀었음. 1판의 표는 그대로 둠 (2026. 12. 11.).",
     "* 제2항과 제5항 표의 환경 이름을 본문의 「도심과 주거」, 「도로와 교통」 등과 맞추고 셀의 가운데점을 풀었음 (2026. 12. 11.)."),
    ("nanx-별표-2", "* 2판 전용 표 개체(t4316n)로 두어 1판의 표는 그대로 둠.\n", ""),
]
GLOBAL = [("개정안 버전 2 ", "개정안 "), ("[2판 추가 사유 (", "[추가 사유 (")]
LEFT = re.compile(r"버전 ?[12]|[12]판")


def walk(n):
    if isinstance(n, list):
        for c in n:
            yield from walk(c)
        return
    yield n
    yield from walk(n.get("children") or [])


doc = json.load(io.open(SRC, encoding="utf-8"))
nodes = {x["id"]: x for x in walk(doc["next"][0]["tree"]) if x.get("id")}

if not any(LEFT.search(x.get("reason") or "") for x in nodes.values()):
    print("모두 이미 적용됨, 멈춤")
    sys.exit(0)

n = 0
for nid, old, new in EDITS:
    r = nodes[nid].get("reason") or ""
    c = r.count(old)
    if c == 0 and (new and new in r or not new):
        print("건너뜀(이미 적용)", nid, old[:30])
        continue
    assert c == 1, (nid, old, c)
    nodes[nid]["reason"] = r.replace(old, new)
    print("고침", nid, "|", old[:40], "->", new[:40])
    n += 1
for x in nodes.values():
    r = x.get("reason") or ""
    for old, new in GLOBAL:
        k = r.count(old)
        if k:
            r = r.replace(old, new)
            print("고침", x["id"], "|", old.strip(), "x%d" % k)
            n += k
            x["reason"] = r

left = [(x["id"], m.group(0)) for x in nodes.values() for m in LEFT.finditer(x.get("reason") or "")]
assert not left, left
print("바꾼 곳", n)
if WRITE:
    io.open(SRC, "w", encoding="utf-8", newline="").write(json.dumps(doc, ensure_ascii=False))
    print("적용함")
else:
    print("보기만 함 (--write 로 적용)")
