# -*- coding: utf-8 -*-
"""작업규정 개정안에서 고른 조만 항별 신구대조표(전문 수록, A3 가로, 쪽 번호)로 짓는다.
「작업규정_항별_신구대조표_A3.hwpx」 와 같은 양식.
python scripts/topic_a3.py <term|safety|safety2|level|level2|drone2|gnss|nrtk|nrtk2|road> <out.hwpx>

  term    용어 변경 조문
  safety  안전관리 조문 (버전 1)
  safety2 안전관리 조문 (버전 2 next[0], 제234조부터 제246조까지)
  level   공공수준점측량 조문 (버전 1)
  level2  공공수준점측량 조문 (버전 2 next[0], 제48조부터 제54조까지)
  drone2  드론레이저측량 조문 (버전 2 next[0], 제119조부터 제133조까지)
  gnss    GNSS, RTK 등이 든 조문
  nrtk    네트워크 RTK 측량 조문 (버전 1)
  nrtk2   네트워크 RTK 측량 조문 (버전 2 next[0], 제69조부터 제87조까지와 제37조, 제169조, 삭제된 현행 제192조, 제193조)
  road    도로대장 작성을 위한 도로 현황측량 (버전 2 next[0] 의 제142조제1호, 제7호와 제152조)

만든 뒤 hwpx 스킬의 fix_namespaces.py, validate_hwpx_package.py, hancom_worker.py --pdf 로
후처리와 검사를 한다."""
import inspect, io, json, os, re, sys, zipfile
sys.stdout.reconfigure(encoding="utf-8")
PROTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROTO, "scripts"))
os.chdir(os.path.join(PROTO, "scripts"))
import formdocs as FD
import genreport_hwpx as G

kind, out = sys.argv[1], os.path.abspath(sys.argv[2])

# ── 생략 표기 끄기 (full_compare 와 같음)
FD._shrink = lambda ts, first, last: "".join(ts)
src = inspect.getsource(FD.build_compare)
for a, b in [
    ("o and nw and o[0] == nw[0] and _bare(o[1]) == _bare(nw[1]) for o, nw in pairs)", "False for o, nw in pairs)"),
    ("if o and nw and _bare(o[1]) == _bare(nw[1]):", "if False:"),
    ('"표기 원칙 — 항마다 칸을 나눔, 변경 없는 부분은 “_”로 생략 표기, "\n                                 "그대로인 항은 (생략)과 (현행과 같음), 개정안 문구는 붉은색 표시"',
     '"표기 원칙 — 항마다 칸을 나누어 현행과 개정안의 전문을 싣고, 바뀐 문구는 붉은색 표시"'),
]:
    assert src.count(a) == 1, a[:50]
    src = src.replace(a, b)
exec(compile(src, "build_compare_full", "exec"), FD.__dict__)
# 같은 항 번호면 짝지어 한 행에서 견줌
psrc = inspect.getsource(FD._pair)
a = "None, a[i], b[j], autojunk=False).ratio() >= 0.4:"
a2 = "if i < i2 and j < j2 and difflib.SequenceMatcher("
assert psrc.count(a) == 1 and psrc.count(a2) == 1
psrc = psrc.replace(a2, "if i < i2 and j < j2 and (olds[i][0] == news[j][0] or difflib.SequenceMatcher(")
psrc = psrc.replace(a, "None, a[i], b[j], autojunk=False).ratio() >= 0.4):")
exec(compile(psrc, "pair_full", "exec"), FD.__dict__)

# 현행 제99조 ①과 ②는 개정안 제142조제1호 하나로 합쳐졌으므로 한 행에서 견줌
_pair0 = FD._pair
def _pair_road(olds, news):
    if (len(olds) == 2 and len(news) == 1 and news[0][1].startswith('1. "노선측량"')):
        return [((olds[0][0], olds[0][1] + chr(10) + olds[1][1]), news[0])]
    return _pair0(olds, news)
FD._pair = _pair_road

D = json.load(io.open(os.path.join(PROTO, "data", "draft2025.json"), encoding="utf-8"))


def walk(tree):
    res = []
    def rec(ns, d):
        for x in ns:
            res.append((d, x))
            rec(x.get("children") or [], d + 1)
    rec(tree, 0)
    return res


def why_of(x):
    rs = G.reason_secs(x.get("reason"))
    what = G.uniq(G.clean(G.pick(rs, G.SEC_WHAT)))
    why = G.uniq(G.clean(G.pick(rs, G.SEC_WHY)))
    # 삭제 행은 이어받는 조문(개정 내용)만으로는 삭제 이유가 드러나지 아니하므로
    # 개정 사유를 「삭제 이유: 」로 앞에 붙인다 (2026-12-14 삭제 사유 규칙)
    if deleted(x) and why and what:
        return G.uniq(["삭제 이유: " + why[0]] + why[1:] + what)
    return what or why


def G_REG_BODY(jo):
    R = json.load(io.open(os.path.join(PROTO, "data", "reg01.json"), encoding="utf-8"))
    for _d, x in walk(R["tree"]):
        if x.get("legacyNo") == jo:
            return x["body"]
    raise SystemExit(jo)


arts = [x for _d, x in walk(D["tree"]) if x.get("level") == "조" and not x.get("annexRef")]
deleted = lambda x: x.get("status") == "삭제" or x.get("isDeleted")
no = lambda x: x.get("no") or 0

if kind == "term":
    RENAME = {6, 29, 37, 50, 56, 57, 58, 62, 68, 71}
    RENAME_DEL = {"제44조", "제45조"}
    pick = [x for x in arts if x.get("changeKind") == "용어"
            or (not deleted(x) and no(x) in RENAME)
            or (deleted(x) and x.get("legacyNo") in RENAME_DEL)]
    label = "용어 변경 조문"
elif kind == "safety":
    OLD = {"제%d조" % n for n in range(169, 179)}
    pick = [x for x in arts if (not deleted(x) and 224 <= no(x) <= 236)
            or (deleted(x) and x.get("legacyNo") in OLD)]
    label = "안전관리 조문"
elif kind == "safety2":
    # 2판(next[0])의 제6편 안전관리. 2판은 제150조, 제161조와 드론레이저측량 8개 조(제126조부터 제133조까지)가 신설되어 번호가 밀림 (2026-12-10).
    # 별표 51(안전관리비 계상 요율) 삭제와 제231조의 「측량대가의 기준」 연계를 담는다 (2026-12-09)
    OLD = {"제%d조" % n for n in range(169, 179)}
    a2 = [x for _d, x in walk(D["next"][0]["tree"]) if x.get("level") == "조" and not x.get("annexRef")]
    pick = [x for x in a2 if (not deleted(x) and 234 <= no(x) <= 246)
            or (deleted(x) and x.get("legacyNo") in OLD)]
    # 발주처 검토자료에는 「개정안 버전 2」 대신 「개정안」으로 씀 (2026. 12. 15.)
    label = "안전관리 조문, 개정안"
elif kind == "level":
    OLD = {"제%d조" % n for n in range(32, 44)}       # 현행 제2편 제3장 공공수준점측량
    pick = [x for x in arts if (not deleted(x) and 48 <= no(x) <= 54)
            or (deleted(x) and x.get("legacyNo") in OLD)]
    label = "공공수준점측량 조문"
elif kind == "level2":
    # 2판(next[0])의 제2편 제3장 공공수준점측량(제48조부터 제54조까지). 제50조제4항 틸팅나사법 관측거리
    # 정정(2026-12-02)을 담는다. 현행 제34조부터 제37조까지, 제42조, 제43조는 삭제된 조로 함께 싣는다.
    OLD = {"제%d조" % n for n in range(32, 44)}
    a2 = [x for _d, x in walk(D["next"][0]["tree"]) if x.get("level") == "조" and not x.get("annexRef")]
    pick = [x for x in a2 if (not deleted(x) and 48 <= no(x) <= 54)
            or (deleted(x) and x.get("legacyNo") in OLD)]
    # 발주처 검토자료에는 「개정안 버전 2」 대신 「개정안」으로 씀 (2026. 12. 15.)
    label = "공공수준점측량 조문, 개정안"
elif kind == "drone2":
    # 2판(next[0])의 제4편 3차원 공간정보 구축 제1장부터 제3장까지(제119조부터 제133조까지).
    # 제3장 무인비행장치 레이저측량 8개 조(제126조부터 제133조까지)는 2026-12-10 신설
    a2 = [x for _d, x in walk(D["next"][0]["tree"]) if x.get("level") == "조" and not x.get("annexRef")]
    pick = [x for x in a2 if not deleted(x) and 119 <= no(x) <= 133]
    assert len(pick) == 15, len(pick)
    # 발주처 검토자료에는 「개정안 버전 2」 대신 「개정안」으로 씀 (2026. 12. 15.)
    label = "드론레이저측량 관련 조문, 개정안"
elif kind == "gnss":
    # 제목이나 본문(현행 본문 포함)에 GNSS, GPS, RTK, 위성측위, 위성항법이 든 조
    pat = re.compile(r"GNSS|GPS|RTK|위성측위|위성항법")
    pick = [x for x in arts if pat.search(chr(10).join(
        (x.get(k) or "") for k in ("title", "body", "wasBody")))]
    label = "GNSS 관련 조문"
elif kind == "nrtk":
    # 제2편 네트워크 RTK 측량 장 전체(제69~87조), 이 장의 현행 조 가운데 삭제된 조,
    # 그 밖에 본문에 네트워크 RTK 가 든 조
    OLD = {"제%d조" % n for n in range(192, 212)}
    pat = re.compile(r"네트워크\s*RTK")
    pick = [x for x in arts if (not deleted(x) and 69 <= no(x) <= 87)
            or (deleted(x) and x.get("legacyNo") in OLD)
            or pat.search(chr(10).join((x.get(k) or "") for k in ("title", "body", "wasBody")))]
    label = "네트워크 RTK 측량 조문"
elif kind == "nrtk2":
    # 버전 2(next[0])의 제2편 제5장 네트워크 RTK 측량(제69조부터 제87조까지), 삭제된 현행 제192조와 제193조,
    # 이 장을 가리키는 제37조와 네트워크 RTK 측량을 쓰는 제169조. 제87조는 2026-12-14 성과패키지 정비(54c3331)를 담음
    a2 = [x for _d, x in walk(D["next"][0]["tree"]) if x.get("level") == "조" and not x.get("annexRef")]
    pick = [x for x in a2 if (not deleted(x) and (69 <= no(x) <= 87 or no(x) in (37, 169)))
            or (deleted(x) and x.get("legacyNo") in ("제192조", "제193조"))]
    pick.sort(key=lambda x: (bool(deleted(x)), no(x)))
    assert len(pick) == 23, len(pick)
    # 발주처 검토자료에는 「개정안 버전 2」 대신 「개정안」으로 씀 (2026. 12. 15.)
    label = "네트워크 RTK 측량 조문, 개정안"
    # 현행 제1항이 정의 문장이어서 정의 조로 옮겨지고 항이 하나씩 당겨진 조(현행 제199조, 제116조)는
    # 같은 항 번호끼리 짝지으면 한 칸씩 어긋나므로, 현행 제1항을 삭제 행으로 두고 나머지를 차례로 짝지음
    _pair1 = FD._pair
    def _pair_defshift(olds, news):
        if (len(olds) == len(news) + 1 and olds
                and re.match(r'①\s*"[^"]+"\s*(이)?란', olds[0][1])):
            return [(olds[0], None)] + list(zip(olds[1:], news))
        return _pair1(olds, news)
    FD._pair = _pair_defshift
    # 현행 제193조 삭제 행은 사유가 8줄(삭제 이유, 옮긴 용어, 고정점, 약칭)이라
    # 기본 상한 6줄이면 뒤의 줄이 잘린다. 이 주제에서만 상한을 늘린다 (2026. 12. 14.)
    FD.HEAD_WHY = 10
elif kind == "road":
    # 2판(next[0])의 도로 현황측량 관련 두 조. 제142조는 1판에서 이미 신설된 정의 조이므로
    # 도로대장과 관련된 제1호(현행 제99조)와 신설 제7호만 견준다.
    T = D["next"][0]["tree"]
    a2 = [x for _d, x in walk(T) if x.get("level") == "조"]
    d142 = next(x for x in a2 if x.get("no") == 142 and x.get("title") == "정의")
    d152 = next(x for x in a2 if x.get("title") == "도로 현황측량")
    lines = d142["body"].split(chr(10))
    keep = [re.sub(r"\s*<현행[^>]*>\s*$", "", ln) for ln in lines if re.match(r"(1|7)\. ", ln)]
    assert len(keep) == 2, keep
    was99 = chr(10).join(l for l in G_REG_BODY("제99조").split(chr(10)))
    A = dict(d142, children=[], status="개정", legacyNo="제99조", wasBody=was99,
             body=chr(10).join(keep),
             reason="[변경 사유]" + chr(10) + "○ 개정 내용:" + chr(10)
             + "* 현행 제99조의 「노선측량」과 「선상시설물」 정의를 제142조제1호 하나로 합침(1판)." + chr(10)
             + "* 노선측량의 쓰임에 「준공 후 현황 파악」을 더함(2판)." + chr(10)
             + "* 제7호 「도로 현황측량」 정의를 신설함(2판)." + chr(10)
             + "* 제2호부터 제6호까지와 각 호 앞의 문장은 도로대장과 관련이 없어 이 표에서 뺌.")
    B = dict(d152, children=[], legacyNo="")
    pick = [A, B]
    label = "도로대장 작성을 위한 도로 현황측량"
else:
    sys.exit("kind?")

for x in pick:
    print("  제%s조 %s [%s] 현행 %s" % (x.get("no"), x.get("title"), x.get("status"), x.get("legacyNo") or "-"))

tree = [dict(x, children=[]) for x in pick]
tmp = out + ".a4.hwpx"
p, n = FD.build_compare(tmp, tree, "공공측량 작업규정", "reg01", walk, why_of)

# ── 제목에 범위를 밝히고 A3 가로로 넓히고 쪽 번호를 넣는다 (a3ify 와 같음)
with zipfile.ZipFile(p) as z:
    items = [(i, z.read(i.filename)) for i in z.infolist()]
sec = dict((i.filename, b) for i, b in items)["Contents/section0.xml"].decode("utf-8")
old = "[붙임] 공공측량 작업규정 일부 개정(안) 신ㆍ구대조표"
assert sec.count(old) == 1
sec = sec.replace(old, old + " (%s)" % label, 1)

A3_S, A3_L = 84188, 119055
pp = re.search(r'<hp:pagePr [^>]*>', sec).group(0)
w = int(re.search(r'width="(\d+)"', pp).group(1)); h = int(re.search(r'height="(\d+)"', pp).group(1))
mg = re.search(r'<hp:margin [^>]*>', sec).group(0)
ml = int(re.search(r'left="(\d+)"', mg).group(1)); mr = int(re.search(r'right="(\d+)"', mg).group(1))
k = (A3_L - ml - mr) / (max(w, h) - ml - mr)
nw, nh = (A3_S, A3_L) if w < h else (A3_L, A3_S)
sec = sec.replace(pp, pp.replace('width="%d"' % w, 'width="%d"' % nw).replace('height="%d"' % h, 'height="%d"' % nh), 1)
scale = lambda m: '%s%d' % (m.group(1), round(int(m.group(2)) * k))
parts = re.split(r"(<hp:tbl\b.*?</hp:tbl>)", sec, flags=re.S)
for i, part in enumerate(parts):
    if part.startswith("<hp:tbl"):
        part = re.sub(r'(<hp:sz width=")(\d+)', scale, part)
        parts[i] = re.sub(r'(<hp:cellSz width=")(\d+)', scale, part)
sec = "".join(parts)
sec = re.sub(r"<hp:linesegarray>.*?</hp:linesegarray>", "", sec, flags=re.S)
if "<hp:pageNum " not in sec:
    m = re.search(r"<hp:ctrl>\s*<hp:colPr [^>]*/>\s*</hp:ctrl>", sec)
    assert m
    sec = sec[:m.end()] + '<hp:ctrl><hp:pageNum pos="BOTTOM_CENTER" formatType="DIGIT" sideChar="-"/></hp:ctrl>' + sec[m.end():]

with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
    for i, b in items:
        if i.filename == "Contents/section0.xml":
            b = sec.encode("utf-8")
        zo.writestr(i, b)
os.remove(p)
print("조 %d 대조 %d 배율 %.3f -> %s" % (len(pick), n, k, out))
