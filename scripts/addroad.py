# -*- coding: utf-8 -*-
"""도로법, 도로법 시행령, 도로법 시행규칙을 별표, 별지와 함께 색인한다.

공개 OpenAPI(DRF, OC=test)가 서버 IP 등록을 요구하게 되어 gendata.fetch_lines 가
더는 조문을 받지 못한다. 그래서 국가법령정보센터 화면이 쓰는 본문 경로
(lsInfoR.do)의 HTML 에서 조문과 별표, 별지 목록을 뽑는다.

  본문   <p class="gtit">          편, 장, 절, 관 머리
         <p class="pty1_p4">       조 첫 줄
         <p class="pty1_de2...">   항, 호
         <p class="pty1_de3">      목
  부칙   id="arDivArea" 뒤는 담지 아니한다
  별표   [별표 N] 제목 + flDownload.do (HWP, PDF)

도로법(reg42)은 같은 id 로 새 시행본에 맞춰 다시 쓰고, 시행령과 시행규칙은
빈 번호에 얹는다.

사용:  python scripts/addroad.py [--dry]
"""
import html as H
import io, json, os, re, sys, time, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gendata as G

sys.stdout.reconfigure(encoding="utf-8")
OUT = G.OUT
SITE = "https://www.law.go.kr"
UA = {"User-Agent": G.UA["User-Agent"], "Referer": SITE + "/"}

# (정식명, 서고 id 또는 None, 갈래)
WANT = [
    ("도로법", "reg42", "under"),
    ("도로법 시행령", None, "under"),
    ("도로법 시행규칙", None, "under"),
]


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read().decode("utf-8", "replace")


def locate(name):
    """화면 주소에서 현행 (lsiSeq, efYd) 를 얻는다"""
    t = get(SITE + "/" + urllib.parse.quote("법령") + "/" + urllib.parse.quote(name.replace(" ", "")))
    seq = re.search(r"lsiSeq\s*:\s*'(\d+)", t)
    ef = re.search(r"efYd\s*:\s*'(\d+)", t)
    if not seq or not ef:
        raise RuntimeError("화면에서 일련번호를 찾지 못함")
    return seq.group(1), ef.group(1)


def text(frag):
    # 인용 링크(<a>)가 글자 사이에 끼어 있으므로 태그는 빈 문자열로 지운다.
    # 줄바꿈 태그만 띄어 쓴다.
    s = re.sub(r"<input[^>]*>", "", frag)
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = H.unescape(s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


RE_P = re.compile(r'<p class="(gtit|pty1_p4|pty1_de2|pty1_de2_1|pty1_de2h|pty1_de3)"[^>]*>(.*?)</p>', re.S)
RE_HEAD = re.compile(r"\[\s*시행\s*([^\]]+)\]\s*\[\s*(\S+?)\s*제\s*([0-9\-]+)\s*호\s*,\s*([^,\]]+)")
RE_ANX = re.compile(
    r"bylInfoDiv\('(\d+)'\);\"\s*href=\"#AJAX\">\s*\[\s*(별표|별지)\s*([^\]]+?)\s*\]\s*([^<]*?)\s*</a>(.*?)</li>",
    re.S)


def ymd(s):
    p = [x for x in re.split(r"[^0-9]+", s) if x]
    return "%04d%02d%02d" % tuple(int(x) for x in p[:3]) if len(p) >= 3 else ""


def parse(page):
    flat = text(page[:20000])
    m = RE_HEAD.search(flat)
    meta = {"effective": ymd(m.group(1)), "kind": m.group(2), "no": m.group(3),
            "promulgated": ymd(m.group(4))} if m else {}

    cut = page.find('id="arDivArea"')
    body = page[:cut] if cut > 0 else page
    lines = [text(x) for _c, x in RE_P.findall(body)]
    lines = [x for x in lines if x]

    annex = []
    for _seq, gubun, no, title, rest in RE_ANX.findall(page):
        fl = re.findall(r'flDownload\.do\?gubun=&amp;flSeq=(\d+)&amp;bylClsCd=\d+">\s*<img alt="(HWP|PDF)', rest)
        links = {k.lower(): SITE + "/LSW/flDownload.do?flSeq=" + s for s, k in fl}
        if gubun == "별지":
            # 「제22호서식」 → no 「22」, 「제1호의2서식」 → 「1의2」
            mm = re.match(r"제\s*(\d+)\s*호(?:의\s*(\d+))?\s*서식", no)
            gubun = "서식"
            no = (mm.group(1) + ("의" + mm.group(2) if mm.group(2) else "")) if mm else no
        else:
            no = re.sub(r"\s+", "", no)
        annex.append({"gubun": gubun, "no": no, "title": H.unescape(title).strip(),
                      "hwp": links.get("hwp", ""), "pdf": links.get("pdf", "")})
    return meta, lines, annex


def annex_tree_of(sid, annex):
    groups = {}
    for a in annex:
        groups.setdefault(a["gubun"], []).append(a)
    out = []
    for gi, (gubun, arr) in enumerate(groups.items(), start=1):
        kids = []
        for a in arr:
            links = " / ".join("%s %s" % (k.upper(), a[k]) for k in ("hwp", "pdf") if a.get(k))
            label = ("별지 제%s호서식" % a["no"]) if gubun == "서식" else ("%s %s" % (gubun, a["no"]))
            kids.append({
                "id": "%s-anx-%s-%s" % (sid, gubun, a["no"]), "level": "조", "no": 0, "branch": 0,
                "title": a["title"], "body": links, "status": "유지",
                "legacyNo": label, "reason": "", "sourceRef": None, "history": [],
                "annexRef": {"gubun": gubun, "no": a["no"], "hwp": a.get("hwp"), "pdf": a.get("pdf")},
                "children": [], "collapsed": False,
            })
        out.append({
            "id": "%s-anxgrp-%d" % (sid, gi), "level": "편", "no": 0, "branch": 0,
            "title": "%s (%d건)" % ("별지 서식" if gubun == "서식" else gubun, len(arr)),
            "body": "", "status": "유지", "legacyNo": "", "reason": "", "sourceRef": None,
            "history": [], "isAnnex": True, "children": kids, "collapsed": True,
        })
    return out


def check_numbers(tree):
    bad = []

    def w(ns):
        for n in ns:
            if n.get("level") == "조" and n.get("legacyNo"):
                want = "제%d조" % n["no"] + ("의%d" % n["branch"] if n.get("branch") else "")
                if want != n["legacyNo"]:
                    bad.append(n["legacyNo"])
            w(n.get("children") or [])
    w(tree)
    return bad


def next_id(lib):
    used = {r["id"] for r in lib["regulations"]}
    i = 1
    while "reg%02d" % i in used:
        i += 1
    return "reg%02d" % i


if __name__ == "__main__":
    dry = "--dry" in sys.argv
    libpath = os.path.join(OUT, "library.json")
    lib = json.load(io.open(libpath, encoding="utf-8"))
    byname = {G.norm(r["name"]): r for r in lib["regulations"]}

    for name, rid, cat in WANT:
        seq, ef = locate(name)
        page = get(SITE + "/LSW/lsInfoR.do?lsiSeq=%s&chrClsCd=010202&urlMode=lsInfoP&efYd=%s&ancYnChk=0"
                   % (seq, ef))
        meta, lines, annex = parse(page)
        tree = G.build_tree(lines)
        G.renumber(tree)
        stats = {k: G.count(tree, k) for k in G.LEVELS}
        bad = check_numbers(tree)
        old = byname.get(G.norm(name))
        sid = rid or (old["id"] if old else next_id(lib))
        nb = sum(1 for a in annex if a["gubun"] == "별표")
        ns = sum(1 for a in annex if a["gubun"] == "서식")
        print("%s  %s  시행 %s  %s 제%s호  조 %d  장 %d  별표 %d  별지 %d  번호어긋남 %d"
              % (sid, name, meta.get("effective"), meta.get("kind"), meta.get("no"),
                 stats["조"], stats["장"], nb, ns, len(bad)))
        if not stats["조"] or bad:
            print("   건너뜀")
            continue
        if dry:
            continue

        doc = {"id": sid, "name": name, "org": "국토교통부", "kind": meta.get("kind", ""),
               "no": meta.get("no", ""), "promulgated": meta.get("promulgated", ""),
               "effective": meta.get("effective", ef), "lang": "ko", "category": cat,
               "source": SITE + "/LSW/lsInfoP.do?lsiSeq=" + seq,
               "stats": stats, "annex": annex, "annexTree": annex_tree_of(sid, annex), "tree": tree}
        p = os.path.join(OUT, sid + ".json")
        if os.path.exists(p):
            prev = json.load(io.open(p, encoding="utf-8"))
            if "citedIn" in prev:
                doc["citedIn"] = prev["citedIn"]

        # 원문 hwpx 와 pdf 를 App\관련규정 과 data\원문\<id> 에 담는다 (lawget 과 같은 이름 꼴)
        import lawget
        stem = "%s(%s)(제%s호)(%s)" % (name, doc["kind"].replace(" ", ""), doc["no"], doc["effective"])
        ddir = os.path.join(OUT, "원문", sid)
        box = os.path.join(lawget.BOX, "지하시설물관련법령")
        os.makedirs(ddir, exist_ok=True)
        os.makedirs(box, exist_ok=True)
        files = []
        ref = SITE + "/LSW/lsInfoP.do?lsiSeq=%s&efYd=%s" % (seq, ef)
        for (blob, ct), ext in zip(lawget.grab("법령", seq, ef, "010202", ref), (".hwpx", ".pdf")):
            if not blob:
                print("   원문%s 받지 못함 (%s)" % (ext, str(ct)[:40]))
                continue
            for d in (ddir, box):
                io.open(os.path.join(d, stem + ext), "wb").write(blob)
            files.append("data/원문/%s/%s%s" % (sid, stem, ext))
            print("   원문%s %d bytes" % (ext, len(blob)))
        if files:
            doc["docFile"] = files[0]
            doc["docFiles"] = files
        with io.open(p, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))

        e = old or {"id": sid}
        for k in ("name", "org", "kind", "no", "effective", "lang", "category", "source", "stats"):
            e[k] = doc[k]
        e["file"] = sid + ".json"
        e["hasFullText"] = True
        e["annexCount"] = len(annex)
        for k in ("docFile", "docFiles"):
            if k in doc:
                e[k] = doc[k]
        if not old:
            lib["regulations"].append(e)
            byname[G.norm(name)] = e
        time.sleep(0.5)

    if not dry:
        lib["generated"] = time.strftime("%Y-%m-%d")
        with io.open(libpath, "w", encoding="utf-8") as f:
            json.dump(lib, f, ensure_ascii=False, indent=1)
        print("library.json 총 %d종" % len(lib["regulations"]))
