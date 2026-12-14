"""개정안 버전 2 제124조부터 제133조까지와 별표 58 사유의 「연구책임자 모의 검토 승인」을 「연구진 내부 검토」로 고친다.

기본은 보기만 하고, --write 로 적용함. 이미 적용되었으면 멈춤.
"""
import json, sys

PATH = "data/draft2025.json"
IDS = ["def-4-3", "n4-3-1", "dlsm-plan", "dlsm-calib", "dlsm-gcp", "dlsm-traj",
       "dlsm-density", "dlsm-accuracy", "dlsm-class", "dlsm-product", "nanx-별표-dlsm"]
OLD = "(연구책임자 모의 검토 승인, 2026. 12. 9. 정비 사항 반영)"
NEW = "(연구진 내부 검토, 2026. 12. 9. 정비 사항 반영)"


def walk(n):
    yield n
    for c in n.get("children") or []:
        yield from walk(c)


def main():
    raw = open(PATH, encoding="utf-8").read()
    d = json.loads(raw)
    t = d["next"][0]["tree"]
    nodes = {n.get("id"): n for r in (t if isinstance(t, list) else [t]) for n in walk(r)}
    hits = 0
    for i in IDS:
        n = nodes[i]
        c = (n.get("reason") or "").count(OLD)
        if c != 1:
            sys.exit(f"{i}: 고칠 문구 {c}건 (이미 적용되었거나 문구가 다름)")
        hits += 1
    print(f"고칠 곳 {hits}건")
    if "--write" not in sys.argv:
        print("보기만 함. --write 로 적용")
        return
    for i in IDS:
        nodes[i]["reason"] = nodes[i]["reason"].replace(OLD, NEW)
    out = json.dumps(d, ensure_ascii=False)
    open(PATH, "w", encoding="utf-8", newline="").write(out)
    print("적용함")


if __name__ == "__main__":
    main()
