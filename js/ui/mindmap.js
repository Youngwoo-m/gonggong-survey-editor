/* ============================================================
   ui/mindmap.js — 규정 구조 마인드맵
   왼쪽에 현행, 오른쪽에 개정안의 편과 장을 펼치고, 가운데 선으로
   현행 장의 조가 개정안의 어느 장으로 갔는지 잇는다. 선이 굵을수록
   옮겨 간 조가 많다.
   - 장에 마우스를 올리면 그 장에 닿는 선만 진하게 보인다.
   - 개정안 쪽 편이나 장을 누르면 편집 트리에서 그 자리로 간다.
   - [SVG 저장] 으로 지금 그림을 파일로 내려받는다.
   07.연구진행\작업규정_구조_마인드맵.svg (2026-11-12) 를 편집기 안으로
   옮긴 것이다. 그 그림과 달리 지금 편집 중인 버전을 그대로 그린다.
   ============================================================ */

import * as M from "../core/model.js?v=20261116a";
import { esc } from "./html.js?v=20261116a";

const COLORS = ["#2f5d8a", "#2e7d5b", "#8a5a2b", "#7b3f98", "#a23b3b", "#3b6f73", "#555c66", "#6b6b2f"];
const ROW = 24;          // 장 한 줄 높이
const GAP = 18;          // 편 사이 띄움
const TOP = 70;          // 위 여백 (제목줄 아래)
const W = 1600;

const isDel = (n) => !!(n.isDeleted || n.status === "삭제");

/** 그 마디 아래 살아 있는 조 (별표 제외) */
function arts(node) {
  const out = [];
  M.walk(node.children || [], (n) => {
    if (n.level === "조" && !M.isAnnexNode(n) && !isDel(n)) out.push(n);
  });
  return out;
}

/**
 * 트리를 편과 장으로 묶는다.
 * 편 아래 장이 없으면 「장 없음」 한 칸을 둔다. 편이 없는 규정은 장을 맨 위로 쓴다.
 * 살아 있는 조가 하나도 없는 편(삭제 자리표시 모음)은 뺀다.
 */
function groups(tree) {
  const tops = (tree || []).filter((n) => n.level === "편");
  const parts = [];
  const mk = (top, i) => {
    const chs = (top.children || []).filter((c) => c.level === "장");
    const list = chs.length
      ? chs.map((c) => ({ node: c, label: M.shortLabel(c) + (c.title ? " " + c.title : ""), arts: arts(c) }))
      : [{ node: top, label: "장 없음", arts: arts(top), bare: true }];
    // 편 바로 아래 조가 장과 섞여 있으면 「장 밖」 으로 모은다
    if (chs.length) {
      const loose = [];
      for (const c of top.children || []) {
        if (c.level === "조" && !M.isAnnexNode(c) && !isDel(c)) loose.push(c);
      }
      if (loose.length) list.unshift({ node: top, label: "장 밖", arts: loose, bare: true });
    }
    const live = list.filter((g) => g.arts.length);
    if (!live.length) return null;
    return {
      node: top, color: COLORS[i % COLORS.length],
      label: M.shortLabel(top) + (top.title ? " " + top.title : ""),
      chs: live, count: live.reduce((s, g) => s + g.arts.length, 0),
    };
  };
  /* 맨 위에 편과 장이 섞여 있을 수 있다 (성과심사 규정은 장 6개에 삭제 모음 편).
     맨 위의 장과 조는 「본문」 한 묶음으로 모아 편처럼 그린다. */
  const loose = (tree || []).filter((n) => n.level !== "편");
  if (loose.length) {
    const p = mk({ id: "", level: "", title: "", children: loose }, 0);
    if (p) { p.label = "본문"; parts.push(p); }
  }
  tops.forEach((t) => { const p = mk(t, parts.length); if (p) parts.push(p); });
  return parts;
}

export class MindmapView {
  constructor(project, { onJump, targetId } = {}) {
    this.project = project;
    this.onJump = onJump;
    this.getTarget = targetId || (() => project.activeTargetId);
    this.el = null;
    this.targetId = null;
    this.mode = "ch";          // ch 장별, jo 조별
  }

  _treeOf(v) {
    if (!v) return [];
    const reg = (v.tree || []).find((n) => M.isRegNode(n) && n.targetId === this.targetId);
    return reg ? (reg.children || []) : [];
  }

  open() {
    if (this.el) this.close();
    const regs = this.project.regNodes || [];
    this.targetId = this.getTarget() || regs[0]?.targetId || null;
    this.el = document.createElement("div");
    this.el.className = "overlay";
    document.body.appendChild(this.el);
    this._esc = (e) => { if (e.key === "Escape") this.close(); };
    document.addEventListener("keydown", this._esc, true);
    this.el.addEventListener("click", (e) => { if (e.target === this.el) this.close(); });
    this.render();
  }

  close() {
    if (this._esc) document.removeEventListener("keydown", this._esc, true);
    this.el?.remove();
    this.el = null;
  }

  render() {
    const p = this.project;
    const regs = p.regNodes || [];
    const base = p.versions[0];
    const cur = p.current;
    const L = groups(this._treeOf(base));
    const R = groups(this._treeOf(cur));
    const reg = regs.find((n) => n.targetId === this.targetId);
    const svg = this.mode === "jo"
      ? this._svgJo(L, R, reg, cur, this._treeOf(cur))
      : this._svg(L, R, reg, cur);

    this.el.innerHTML = `
<div class="cmp mm-view">
  <div class="cmp-head">
    <div>
      <div class="cmp-title">구조 마인드맵</div>
      <div class="cmp-sub">${this.mode === "jo"
        ? "왼쪽은 현행, 오른쪽은 지금 편집 중인 개정안의 조. 실선은 현행 조가 이어진 개정안 조이고, 점선은 삭제된 현행 조가 개정 사유에 적힌 대로 통합되거나 옮겨 간 조임. 조에 마우스를 올리면 그 조의 선만 보이고, 개정안 쪽 조를 누르면 그 자리로 이동함."
        : "왼쪽은 현행, 오른쪽은 지금 편집 중인 개정안. 가운데 선은 현행 장의 조가 개정안의 어느 장으로 갔는지를 잇고, 굵을수록 조가 많음. 장에 마우스를 올리면 그 장의 선만 보이고, 개정안 쪽 편이나 장을 누르면 그 자리로 이동함."}</div>
    </div>
    <button class="x" data-x="close" title="닫기 (Esc)">✕</button>
  </div>
  <div class="cmp-bar mm-bar">
    <label>개정 대상
      <select id="mmTarget">${regs.map((n) =>
        `<option value="${esc(n.targetId)}"${n.targetId === this.targetId ? " selected" : ""}>${esc(n.short || n.title)}</option>`).join("")}</select>
    </label>
    <span class="mm-mode"><button class="mini2${this.mode === "ch" ? " on" : ""}" data-mode="ch">장별</button><button class="mini2${this.mode === "jo" ? " on" : ""}" data-mode="jo">조별</button></span>
    <span class="mm-ver">현행: ${esc(base?.title || base?.label || "")}, 개정안: ${esc(cur?.label || "")}${cur?.title ? " " + esc(cur.title) : ""}</span>
    <span class="mm-sp"></span>
    <button class="mini2" data-x="svg" title="지금 그림을 SVG 파일로 내려받음">SVG 저장</button>
  </div>
  <div class="cmp-body mm-body">${svg}</div>
</div>`;

    this.el.querySelector('[data-x="close"]').onclick = () => this.close();
    this.el.querySelector("#mmTarget").onchange = (e) => { this.targetId = e.target.value; this.render(); };
    this.el.querySelector('[data-x="svg"]').onclick = () => this._download(reg);
    this.el.querySelectorAll("[data-mode]").forEach((b) => {
      b.onclick = () => { this.mode = b.dataset.mode; this.render(); };
    });
    this._wire();
  }

  /** 현행 조 id -> 현행 장 열쇠, 개정안 조 -> 개정안 장 열쇠, 그 사이 흐름 수 */
  _flows(L, R) {
    const baseOf = new Map();
    L.forEach((pt, pi) => pt.chs.forEach((g, gi) => g.arts.forEach((a) => baseOf.set(a.id, `${pi}:${gi}`))));
    const flows = new Map();
    R.forEach((pt, pi) => pt.chs.forEach((g, gi) => g.arts.forEach((a) => {
      let from = baseOf.get(a.id);
      if (!from) {
        const m = /^(.+)-s\d+$/.exec(String(a.id || ""));   // 현행 조를 나누어 낸 조
        if (m) from = baseOf.get(m[1]);
      }
      if (!from) return;
      const k = `${from}|${pi}:${gi}`;
      flows.set(k, (flows.get(k) || 0) + 1);
    })));
    return flows;
  }

  _layout(parts) {
    let y = TOP;
    const out = [];
    for (const pt of parts) {
      const rows = pt.chs.map((g) => { const r = { g, y: y + ROW / 2 }; y += ROW; return r; });
      out.push({ pt, rows, mid: (rows[0].y + rows[rows.length - 1].y) / 2 });
      y += GAP;
    }
    return { cols: out, h: y };
  }

  _svg(L, R, reg, cur) {
    if (!L.length && !R.length) return `<p class="mm-empty">이 규정에는 편이나 장이 없어 그릴 것이 없음.</p>`;
    const flows = this._flows(L, R);
    const A = this._layout(L), B = this._layout(R);
    const H = Math.max(A.h, B.h) + 40;
    // 짧은 쪽을 가운데로 내린다
    const shift = (lay) => {
      const d = (H - 40 - lay.h) / 2;
      lay.cols.forEach((c) => { c.mid += d; c.rows.forEach((r) => { r.y += d; }); });
    };
    shift(A); shift(B);
    const incoming = new Set([...flows.keys()].map((k) => k.split("|")[1]));
    const outgoing = new Set([...flows.keys()].map((k) => k.split("|")[0]));
    const rootY = H / 2;
    const tw = (s) => Math.min(260, 14 + [...s].length * 12.5);
    const nOf = (parts) => parts.reduce((s, p) => s + p.count, 0);
    const chOf = (parts) => parts.reduce((s, p) => s + p.chs.filter((g) => !g.bare).length, 0);
    const o = [];
    o.push(`<svg xmlns="http://www.w3.org/2000/svg" class="mm-svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-family="Pretendard, 'Malgun Gothic', sans-serif">`);
    o.push(`<rect width="${W}" height="${H}" fill="#fcfcfb"/>`);
    o.push(`<text x="${W / 2}" y="30" text-anchor="middle" font-size="20" font-weight="700" fill="#1f2a33">${esc((reg && (reg.short || reg.title)) || "규정")} 구조: 현행과 개정안</text>`);
    o.push(`<text x="${W / 2}" y="52" text-anchor="middle" font-size="11.5" fill="#5b6670">괄호 안 숫자는 조 수. 삭제된 조와 별표는 넣지 아니함. 기준: ${esc(cur?.label || "")} ${esc(cur?.title || "")}</text>`);

    // 가운데 흐름
    const lx = 690, rx = W - 690;      // 흐름이 시작하고 끝나는 곳
    o.push(`<g class="mm-flows">`);
    for (const [k, n] of flows) {
      const [f, t] = k.split("|");
      const [fp, fg] = f.split(":").map(Number), [tp, tg] = t.split(":").map(Number);
      const y1 = A.cols[fp].rows[fg].y, y2 = B.cols[tp].rows[tg].y;
      const c = L[fp].color, sw = Math.min(10, 1.2 + n * 0.45);
      o.push(`<path data-f="L${f}" data-t="R${t}" d="M${lx},${y1} C${(lx + rx) / 2},${y1} ${(lx + rx) / 2},${y2} ${rx},${y2}" fill="none" stroke="${c}" stroke-width="${sw.toFixed(1)}" stroke-opacity=".45"><title>현행 ${esc(L[fp].chs[fg].label)}에서 개정안 ${esc(R[tp].chs[tg].label)}으로 ${n}개 조</title></path>`);
    }
    o.push(`</g>`);

    const side = (lay, parts, right) => {
      const rootX = right ? W - 60 : 60;
      const ptX = right ? W - 225 : 225;        // 편 상자 가운데
      const dotX = right ? W - 400 : 400;       // 장 점, 글자는 점에서 흐름 쪽으로
      lay.cols.forEach((c, pi) => {
        const pt = c.pt;
        // 뿌리에서 편으로
        const plab = `${pt.label} (${pt.count})`;
        const pw = tw(plab);
        o.push(`<path d="M${rootX},${rootY} C${(rootX + ptX) / 2},${rootY} ${(rootX + ptX) / 2},${c.mid} ${ptX + (right ? pw / 2 : -pw / 2)},${c.mid}" fill="none" stroke="${pt.color}" stroke-width="2"/>`);
        c.rows.forEach((r, gi) => {
          const key = `${right ? "R" : "L"}${pi}:${gi}`;
          const lab = `${r.g.label} (${r.g.arts.length})`;
          const fresh = right && !incoming.has(`${pi}:${gi}`);
          const gone = !right && !outgoing.has(`${pi}:${gi}`);
          const sx = ptX + (right ? -pw / 2 : pw / 2);
          o.push(`<g class="mm-ch${right ? " mm-go" : ""}" data-k="${key}"${right ? ` data-id="${esc(r.g.node.id)}"` : ""}>`);
          o.push(`<path d="M${sx},${c.mid} C${(sx + dotX) / 2},${c.mid} ${(sx + dotX) / 2},${r.y} ${dotX},${r.y}" fill="none" stroke="${pt.color}" stroke-width="1.4"/>`);
          o.push(`<circle cx="${dotX}" cy="${r.y}" r="3.5" fill="${pt.color}"/>`);
          const tl = Math.min(272, [...lab].length * 11.6);          // 글자 폭 어림
          const te = right ? dotX - 8 - tl : dotX + 8 + tl;          // 글자 끝
          o.push(`<line x1="${te}" y1="${r.y}" x2="${right ? rx : lx}" y2="${r.y}" stroke="#c9ced3" stroke-dasharray="2 3"/>`);
          o.push(`<rect x="${right ? dotX - 290 : dotX}" y="${r.y - 10}" width="290" height="20" fill="transparent"/>`);
          o.push(`<text x="${dotX + (right ? -8 : 8)}" y="${r.y + 4}" font-size="12.5" fill="#26313a" text-anchor="${right ? "end" : "start"}">${esc(lab)}</text>`);
          if (fresh || gone) {
            const tag = fresh ? "신설" : "흩어짐";
            const tx = right ? dotX + 26 : dotX - 26;
            o.push(`<rect x="${tx - 20}" y="${r.y - 9}" width="40" height="17" rx="8.5" fill="#fff" stroke="#6b7680"/><text x="${tx}" y="${r.y + 4}" font-size="10" text-anchor="middle" fill="#3a4550">${tag}</text>`);
          }
          o.push(`</g>`);
        });
        const lab = plab, w = pw;
        o.push(`<g class="${right ? "mm-go" : ""}"${right && pt.node.id ? ` data-id="${esc(pt.node.id)}"` : ""}>`);
        o.push(`<rect x="${ptX - w / 2}" y="${c.mid - 14}" width="${w}" height="28" rx="6" fill="#fff" stroke="${pt.color}" stroke-width="1.6"/>`);
        o.push(`<text x="${ptX}" y="${c.mid + 5}" font-size="13.5" font-weight="700" fill="${pt.color}" text-anchor="middle">${esc(lab)}</text></g>`);
      });
      const name = right ? "개정안" : "현행";
      o.push(`<rect x="${rootX - 40}" y="${rootY - 17}" width="80" height="34" rx="8" fill="#1f3448"/>`);
      o.push(`<text x="${rootX}" y="${rootY + 6}" font-size="15" font-weight="700" fill="#fff" text-anchor="middle">${name}</text>`);
      o.push(`<text x="${rootX}" y="${rootY + 36}" font-size="11" fill="#5b6670" text-anchor="middle">${[parts.filter((x) => x.node.level === "편").length + "편", chOf(parts) + "장", nOf(parts) + "조"].filter((x) => !/^0/.test(x)).join(" ")}</text>`);
    };
    side(A, L, false);
    side(B, R, true);
    o.push(`<text x="40" y="${H - 14}" font-size="11" fill="#5b6670">표시: 「신설」 현행에서 이어받은 조가 없는 장, 「흩어짐」 개정안의 어느 장으로도 이어지지 않은 현행 장(조가 모두 삭제되거나 통합됨). 선 색은 현행 편의 색.</text>`);
    o.push(`</svg>`);
    return o.join("\n");
  }

  /**
   * 조별 그림. 양쪽에 조를 한 줄씩 늘어놓고, 짝지은 조를 실선으로 잇는다.
   * 짝은 마디 id 로 짓는다 (현행 조를 나눈 조는 「현행 id-sN」).
   * 삭제된 현행 조는 개정안 트리의 삭제 자리표시에서 개정 사유를 읽어,
   * 「제31조(…)로 통합함」 처럼 적힌 개정안 조로 점선을 긋는다.
   */
  _svgJo(L, R, reg, cur, workTree) {
    if (!L.length && !R.length) return `<p class="mm-empty">이 규정에는 조가 없어 그릴 것이 없음.</p>`;
    const RJ = 17, GCH = 6, GPT = 16, TOPJ = 84;
    const keyOf = (n) => `${n.no}${n.branch && n.branch !== "0" ? "-" + n.branch : ""}`;
    const jl = (n) => {
      const t = `${M.shortLabel(n)} ${n.title || ""}`.trim();
      return [...t].length > 26 ? [...t].slice(0, 25).join("") + "…" : t;
    };
    const lay = (parts) => {
      let y = TOPJ;
      const rows = [], chs = [], pts = [];
      parts.forEach((pt, pi) => {
        const y0 = y;
        pt.chs.forEach((g, gi) => {
          const c0 = y;
          g.arts.forEach((a) => { rows.push({ a, pi, gi, y: y + RJ / 2 }); y += RJ; });
          chs.push({ g, pi, y0: c0, y1: y });
          y += GCH;
        });
        pts.push({ pt, y0, y1: y - GCH });
        y += GPT;
      });
      return { rows, chs, pts, h: y };
    };
    const A = lay(L), B = lay(R);
    const H = Math.max(A.h, B.h) + 30;

    // 짝 짓기
    const leftById = new Map(A.rows.map((r) => [r.a.id, r]));
    const leftByNo = new Map(A.rows.map((r) => [keyOf(r.a), r]));
    const rightByNo = new Map(B.rows.map((r) => [keyOf(r.a), r]));
    const links = [];
    const linked = new Set();
    for (const r of B.rows) {
      let l = leftById.get(r.a.id);
      if (!l) { const m = /^(.+)-s\d+$/.exec(String(r.a.id || "")); if (m) l = leftById.get(m[1]); }
      if (l) { links.push({ l, r, dash: false }); linked.add(l.a.id); r.paired = true; }
    }
    // 삭제 자리표시: legacyNo 로 현행 조를 찾고, 개정 사유에 적힌 조 번호로 개정안 조를 찾는다
    const why = new Map();
    M.walk(workTree || [], (n) => {
      if (!(n.level === "조" && (n.isDeleted || n.status === "삭제") && n.legacyNo)) return;
      const m = /제\s*(\d+)\s*조(?:\s*의\s*(\d+))?/.exec(n.legacyNo);
      const l = m && leftByNo.get(`${m[1]}${m[2] ? "-" + m[2] : ""}`);
      if (!l || linked.has(l.a.id)) return;
      const sec = /○\s*개정 사유:([\s\S]*?)(?:\n○|$)/.exec(n.reason || "");
      const text = sec ? sec[1] : "";
      why.set(l.a.id, text.replace(/[\s*]+/g, " ").trim());
      const seen = new Set();
      for (const t of text.matchAll(/제\s*(\d+)\s*조(?:\s*의\s*(\d+))?\s*\(/g)) {
        const r = rightByNo.get(`${t[1]}${t[2] ? "-" + t[2] : ""}`);
        if (r && !seen.has(r.a.id)) { seen.add(r.a.id); links.push({ l, r, dash: true }); r.got = true; }
      }
      l.gone = true;
    });

    const lx = 640, rx = W - 640;
    const o = [];
    o.push(`<svg xmlns="http://www.w3.org/2000/svg" class="mm-svg mm-jo" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-family="Pretendard, 'Malgun Gothic', sans-serif">`);
    o.push(`<rect width="${W}" height="${H}" fill="#fcfcfb"/>`);
    o.push(`<text x="${W / 2}" y="30" text-anchor="middle" font-size="20" font-weight="700" fill="#1f2a33">${esc((reg && (reg.short || reg.title)) || "규정")} 조항 구조: 현행과 개정안</text>`);
    o.push(`<text x="${W / 2}" y="52" text-anchor="middle" font-size="11.5" fill="#5b6670">실선: 현행 조가 이어진 개정안 조(선 색은 현행 편의 색). 점선: 삭제된 현행 조가 통합되거나 옮겨 간 조. 별표는 넣지 아니함. 기준: ${esc(cur?.label || "")} ${esc(cur?.title || "")}</text>`);
    o.push(`<text x="40" y="72" font-size="13" font-weight="700" fill="#1f3448">현행 ${A.rows.length}조</text>`);
    o.push(`<text x="${W - 40}" y="72" font-size="13" font-weight="700" fill="#1f3448" text-anchor="end">개정안 ${B.rows.length}조</text>`);

    o.push(`<g class="mm-flows">`);
    for (const k of links) {
      const c = k.dash ? "#8a929a" : L[k.l.pi].color;
      const y1 = k.l.y, y2 = k.r.y;
      o.push(`<path data-f="L${esc(k.l.a.id)}" data-t="R${esc(k.r.a.id)}" d="M${lx},${y1} C${(lx + rx) / 2},${y1} ${(lx + rx) / 2},${y2} ${rx},${y2}" fill="none" stroke="${c}" stroke-width="1.1" stroke-opacity=".5"${k.dash ? ' stroke-dasharray="4 3"' : ""}/>`);
    }
    o.push(`</g>`);

    const side = (ly, parts, right) => {
      const bandX = right ? W - 34 : 16;          // 편 띠
      const chX = right ? W - 50 : 50;            // 장 글자
      const dotX = right ? W - 330 : 330;         // 조 점
      for (const p of ly.pts) {
        const goPt = right && p.pt.node.id ? ` class="mm-go" data-id="${esc(p.pt.node.id)}"` : "";
        o.push(`<g${goPt}><rect x="${bandX}" y="${p.y0}" width="18" height="${p.y1 - p.y0}" rx="3" fill="${p.pt.color}"/><title>${esc(p.pt.label)} (${p.pt.count})</title>`);
        if (p.y1 - p.y0 > 60) {
          o.push(`<text transform="translate(${bandX + 13},${(p.y0 + p.y1) / 2}) rotate(-90)" font-size="11" font-weight="700" fill="#fff" text-anchor="middle">${esc(p.pt.label)}</text>`);
        }
        o.push(`</g>`);
      }
      for (const c of ly.chs) {
        const col = parts[c.pi].color;
        const my = (c.y0 + c.y1) / 2;
        const lab = `${c.g.label} (${c.g.arts.length})`;
        const short = [...lab].length > 20 ? [...lab].slice(0, 19).join("") + "…" : lab;
        const goCh = right && c.g.node.id ? ` class="mm-go" data-id="${esc(c.g.node.id)}"` : "";
        o.push(`<g${goCh}><text x="${chX + (right ? -6 : 6)}" y="${my + 4}" font-size="11.5" font-weight="600" fill="${col}" text-anchor="${right ? "end" : "start"}">${esc(short)}</text><title>${esc(lab)}</title></g>`);
        const w = [...short].length * 11;
        const sx = right ? chX - 12 - w : chX + 12 + w;
        for (let y = c.y0 + RJ / 2; y < c.y1; y += RJ) {
          o.push(`<path d="M${sx},${my} C${(sx + dotX) / 2},${my} ${(sx + dotX) / 2},${y} ${dotX},${y}" fill="none" stroke="${col}" stroke-width=".8" stroke-opacity=".6"/>`);
        }
      }
      for (const r of ly.rows) {
        const col = parts[r.pi].color;
        const lab = jl(r.a);
        const tl = Math.min(290, [...lab].length * 11);
        const te = right ? dotX - 6 - tl : dotX + 6 + tl;
        const st = right ? (r.a.status || "") : "";
        const tip = right
          ? `${M.shortLabel(r.a)} ${r.a.title || ""}${st ? ` [${st}]` : ""}${r.a.legacyNo ? `, 현행 ${r.a.legacyNo}` : ""}`
          : `${M.shortLabel(r.a)} ${r.a.title || ""}${r.gone ? `. 삭제: ${why.get(r.a.id) || ""}` : ""}`;
        o.push(`<g class="mm-ch${right ? " mm-go" : ""}" data-k="${right ? "R" : "L"}${esc(r.a.id)}"${right ? ` data-id="${esc(r.a.id)}"` : ""}>`);
        o.push(`<title>${esc(tip)}</title>`);
        o.push(`<rect x="${right ? dotX - 300 : dotX}" y="${r.y - RJ / 2}" width="300" height="${RJ}" fill="transparent"/>`);
        o.push(`<circle cx="${dotX}" cy="${r.y}" r="2.2" fill="${col}"/>`);
        o.push(`<text x="${dotX + (right ? -6 : 6)}" y="${r.y + 4}" font-size="11" fill="#26313a" text-anchor="${right ? "end" : "start"}">${esc(lab)}</text>`);
        o.push(`<line x1="${te}" y1="${r.y}" x2="${right ? rx : lx}" y2="${r.y}" stroke="#d5d9dd" stroke-dasharray="1.5 3"/>`);
        let tag = "";
        if (right && !r.paired) tag = r.got ? "통합" : "신설";
        else if (!right && !linked.has(r.a.id)) tag = "삭제";
        if (tag) {
          const tx = right ? rx - 22 : lx + 22;
          const red = tag === "삭제";
          o.push(`<rect x="${tx - 17}" y="${r.y - 7}" width="34" height="14" rx="7" fill="#fff" stroke="${red ? "#b23b3b" : "#6b7680"}"/><text x="${tx}" y="${r.y + 3.5}" font-size="9.5" text-anchor="middle" fill="${red ? "#b23b3b" : "#3a4550"}">${tag}</text>`);
        }
        o.push(`</g>`);
      }
    };
    side(A, L, false);
    side(B, R, true);
    o.push(`</svg>`);
    return o.join("\n");
  }

  _wire() {
    const body = this.el.querySelector(".mm-body");
    const svg = body.querySelector("svg");
    if (!svg) return;
    const paths = [...svg.querySelectorAll(".mm-flows path")];
    svg.querySelectorAll(".mm-ch").forEach((g) => {
      const k = g.dataset.k;
      g.addEventListener("mouseenter", () => {
        svg.classList.add("mm-focus");
        paths.forEach((p) => p.classList.toggle("on", p.dataset.f === k || p.dataset.t === k));
      });
      g.addEventListener("mouseleave", () => {
        svg.classList.remove("mm-focus");
        paths.forEach((p) => p.classList.remove("on"));
      });
    });
    svg.querySelectorAll(".mm-go[data-id]").forEach((g) => {
      g.addEventListener("click", () => {
        const id = g.dataset.id;
        if (!id) return;
        this.close();
        this.onJump?.(id);
      });
    });
  }

  _download(reg) {
    const svg = this.el.querySelector(".mm-body svg");
    if (!svg) return;
    const text = '<?xml version="1.0" encoding="UTF-8"?>\n' + svg.outerHTML.replace(/ class="[^"]*"/g, "");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "image/svg+xml;charset=utf-8" }));
    a.download = `${(reg && (reg.short || reg.title)) || "규정"}_구조_마인드맵_${this.mode === "jo" ? "조별" : "장별"}_${this.project.current?.label || ""}.svg`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
}
