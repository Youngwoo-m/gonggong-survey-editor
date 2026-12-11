# -*- coding: utf-8 -*-
"""기술검토위원회 관련 조(개정안 2판 next[0] 의 제14조, 제21조, 제26조)로 개정안과 조별 신구대조표를 짓는다.
항별 A3 신구대조표는 항마다 손으로 적은 사유가 있어 이 스크립트로 짓지 아니한다.

python scripts/committee_hwpx.py <개정안.hwpx> <신구대조표.hwpx>
만든 뒤 hwpx 스킬의 fix_namespaces.py, validate_hwpx_package.py, hancom_worker.py --pdf 로 검사한다."""
import io, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
PROTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROTO, "scripts"))
out_draft, out_cmp = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.chdir(os.path.join(PROTO, "scripts"))
import formdocs as FD
import genreport_hwpx as G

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
    return (G.uniq(G.clean(G.pick(rs, G.SEC_WHAT)))
            or G.uniq(G.clean(G.pick(rs, G.SEC_WHY))))


arts = [x for _d, x in walk(D["next"][0]["tree"]) if x.get("level") == "조" and not x.get("annexRef")
        and not (x.get("status") == "삭제" or x.get("isDeleted"))]
pick = [x for n in (14, 21, 26) for x in arts if x.get("no") == n]
assert [x["title"] for x in pick] == ["기술검토위원회 구성 및 운영", "기술중립성 및 신기술 특례",
                                      "성능 입증에 따른 동등성 인정"], [x["title"] for x in pick]
tree = [dict(x, children=[]) for x in pick]
p = FD.build_draft(out_draft, tree, "공공측량 작업규정 일부", "reg01", {}, walk=walk)
print("개정안 ->", p)
p, n = FD.build_compare(out_cmp, tree, "공공측량 작업규정", "reg01", walk, why_of)
print("신구대조표 조 %d ->" % n, p)
