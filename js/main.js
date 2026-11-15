/* ============================================================
   main.js — 앱 조립 (1단계 프로토타입)
   ============================================================ */
import * as M from "./core/model.js?v=20261116a";
import { Project } from "./core/project.js?v=20261116a";
import * as FS from "./adapters/fileio.js?v=20261116a";
import * as AUTO from "./adapters/autosave.js?v=20261116a";
import { TreeView } from "./ui/tree.js?v=20261116a";
import { DetailPanel, MAX_MB, setWord } from "./ui/detail.js?v=20261116a";
import { CompareView } from "./ui/compare.js?v=20261116a";
import { VersionsView } from "./ui/versions.js?v=20261116a";
import { HistoryView } from "./ui/history.js?v=20261116a";
import { ShareView, AUTOPUSH } from "./ui/share.js?v=20261116a";
import { ValidateView } from "./ui/validate.js?v=20261116a";
import { RefPicker } from "./ui/refpicker.js?v=20261116a";
import { AIView } from "./ui/ai.js?v=20261116a";
import { CiteCheckView } from "./ui/citecheck.js?v=20261116a";
import { TermsView } from "./ui/terms.js?v=20261116a";
import { MindmapView } from "./ui/mindmap.js?v=20261116a";
import { scanCitations, neededDocs, gradeAll } from "./core/citecheck.js?v=20261116a";
import * as GH from "./adapters/github.js?v=20261116a";
import { extractLines } from "./core/importer.js?v=20261116a";
import { buildAuto, buildStructure } from "./core/structure.js?v=20261116a";
import * as SRC from "./core/srcfp.js?v=20261116a";
import { translateTree, DICT_SIZE } from "./core/translate.js?v=20261116a";
import { ObjectStore, fitTable, imgIdsIn } from "./core/objects.js?v=20261116a";
import { loadTargets, allTargets, targetById, firstTarget, nextRevLabel, verPrefixOf } from "./core/targets.js?v=20261116a";
import { regFingerprint, TERM_RULES } from "./core/xrefs.js?v=20261116a";
import { setRegulation as setAIRegulation } from "./core/aitasks.js?v=20261116a";
import { fmtDate } from "./ui/html.js?v=20261116a";
import { printReg, regHtml } from "./ui/printdoc.js?v=20261116a";
import { askYesNo, askBox } from "./ui/ask.js?v=20261116a";

const $ = (s) => document.querySelector(s);
const NL = "\n";
/* 편집기를 한 벌로 합치면서 '이 화면이 어느 편집기인가' 라는 물음이 없어졌다.
   대신 '지금 어느 규정에 손대고 있는가' 를 묻는다 — 트리에서 고른 조문이 정한다.
   참조 창 두 개와 AI 도우미가 이 값을 따라온다. */
let APP = null;                      // 지금 손대는 개정 대상 (등록부 한 줄)
const activeTarget = () => APP;
const project = new Project();
const objects = new ObjectStore();
const pickers = {};        // idx -> RefPicker
const compare = new CompareView(project);
const versions = new VersionsView(project, {
  onCompare: (fromId, toId) => compare.open(fromId, toId, scopedTargetId()),
});
const share = new ShareView(project, {
  getPayload: () => project.toJSON(),
  onToast: (m, ms) => toast(m, ms),
  onOpen: (data, meta) => {
    project.fromJSON(data);
    project.remote = meta;
    project.author = GH.getAuthor();
    syncRefLibrary();
    restorePaneStates();
    project.dirty = !!meta.atCommit;
    project.emit(meta.atCommit ? `과거 시점 ${meta.atCommit} 을 열었습니다.` : "서버에서 열었습니다.");
  },
  onSaved: (meta) => {
    project.remote = meta;
    project.dirty = false;
    project.emit("서버에 저장했습니다.");
  },
});
const validator = new ValidateView(project, { onJump: (id) => jumpToNode(id) });
const ai = new AIView(project, {
  getRef: () => { const p = paneOf("ref2"); return p && p.doc ? { name: p.doc.name, tree: p.tree } : null; },
  onToast: (m, ms) => toast(m, ms),
  onJump: (id) => jumpToNode(id),
  onReport: () => doCommand("reportRun"),   // 창 안의 [보고서 생성]
  /* 붙박이 자리는 그대로 두되, 메뉴의 [✦AI] 와 Ctrl+I 는 큰 창으로 부른다
     (doCommand 의 "ai"). 붙박이는 다른 자리에서 필요할 때 쓴다. */
  host: $("#aiDock"),
});
const citecheck = new CiteCheckView({
  onJump: (id) => jumpToNode(id),
  onOpenRef: (regId) => { $("#refSelect2").value = regId; setRefDoc("ref2", regId); },
});
/* 용어 통일 결과 창 — 무엇이 어디서 어떻게 바뀌는지 보이고 나서 묻는다.
   맞추는 일은 project.unifyTerms() 가 한다. */
const termsView = new TermsView({
  onJump: (id) => jumpToNode(id),
  onApply: (canons) => {
    const r = project.unifyTerms({ only: canons });
    toast(r.count
      ? `용어를 맞췄습니다 — ${r.count}곳 · 조문 ${r.nodes}개
`
        + "조문마다 변경 사유에 근거를 남겼습니다."
      : "읽기 전용 판이라 맞추지 못했습니다 — 새 개정안을 만든 뒤 다시 하십시오.", 6000);
    return r;
  },
});
const history = new HistoryView(project, {
  onJump: (nodeId, versionId) => {
    if (versionId && versionId !== project.currentId) project.switchVersion(versionId);
    jumpToNode(nodeId);
  },
});

const mindmap = new MindmapView(project, {
  onJump: (id) => jumpToNode(id),
  targetId: () => scopedTargetId() || project.activeTargetId,
});

function jumpToNode(nodeId) {
  if (!M.findNode(project.tree, nodeId)) {
    toast("이 항목은 현재 버전에서 삭제되어 원래 위치로 이동할 수 없습니다.", 4000);
    return false;
  }
  expandAncestors(project.tree, nodeId);
  project.select(nodeId);
  setEditTree(nodeId);
  editTree.scrollToId?.(nodeId);
  return true;
}

let library = null;          // library.json
const refCache = new Map();

/** 참조 규정 패널 2개 — 각각 독립된 규정을 띄운다 */
const refPanes = [
  { key: "ref1", idx: 1, doc: null, tree: null, selectedId: null, hits: [], hitAt: -1, mode: "orig" },
  { key: "ref2", idx: 2, doc: null, tree: null, selectedId: null, hits: [], hitAt: -1, mode: "orig" },
];
const paneOf = (key) => refPanes.find((p) => p.key === key);

/** 참조 규정을 인쇄용 쪽으로 펼친다 — 인쇄 창에서 'PDF로 저장' 을 고르면 PDF 가 된다.
    별표는 원본 파일이 있지만 참조 규정은 색인해 둔 조문뿐이라 내려받을 것이 없었다. */
function printPane(key) {
  const p = paneOf(key);
  if (!p || !p.doc) { toast("먼저 참조할 규정을 고르십시오."); return; }
  const n = (p.doc.stats && p.doc.stats["조"]) || 0;
  toast(`${p.doc.name} 을(를) 인쇄용 쪽으로 폅니다${n ? ` — 조 ${n}개` : ""}.`, 3500);
  printReg(p.doc, { mode: p.mode || "both" });
}

/** 파일 하나를 내려받게 한다 */
function dropFile(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

/**
 * 참조 창의 규정을 파일로 내려받는다.
 *
 * 두 갈래가 있다.
 *
 *   ㉠ 원문 파일이 서고에 딸려 있으면(docFile) 그 파일을 그대로 준다.
 *      발행처가 낸 것이므로 이것이 참말 원문이다.
 *
 *   ㉡ 없으면 색인한 조문으로 한 장을 지어 준다. 이때 화면에서 고른
 *      원문ㆍ번역ㆍ대역을 그대로 따른다 —— 국외 규정을 번역으로 보다가
 *      내려받으면 번역이 나와야 한다.
 *
 * ㉡ 은 발행처의 원본이 아니므로 파일 이름에 「색인본」 을 밝힌다.
 */
/**
 * 지금 보고 있는 개정안을 파일로 내려받는다.
 *
 * 참조 창의 [원문 내려받기] 와 같은 길을 쓴다 —— 화면과 파일이 어긋나지
 * 아니하려면 한 자리에서 지어야 한다(ui/printdoc.js 의 regHtml).
 *
 * 개정안은 서고의 규정과 달리 발행처의 원본이 없다. 짓고 있는 문안이므로
 * 파일 이름과 문서 머리에 판 이름(작업-1.10 따위)을 함께 적어, 어느 판을
 * 뽑은 것인지 뒤에도 알 수 있게 한다.
 */
/**
 * 내려받기에 실을 것을 모은다 —— 본문 속 개체와 별표ㆍ별지 서식.
 *
 * 개체는 data/objects 에 XML 로 있고, 별표는 그 아래 annex 에 있다.
 * 사람이 [바뀐 서식 파일] 로 한/글 파일을 올렸으면 그것이 갈음하므로
 * 그 파일에서 표를 뽑는다.
 * @returns {Promise<{objects:Map, annexes:Map}>}
 */
async function gatherForDownload(reg) {
  const objMap = new Map();
  const annexes = new Map();
  const regId = baseRegIdOf[reg.targetId];
  const draftId = draftRegIdOf[reg.targetId];
  const nodes = [];
  M.walk(reg.children || [], (n) => nodes.push(n));

  /* 개체 —— 어느 규정 자리에 있는지 모르므로 개정안 자리를 먼저 본다 */
  const ids = new Set();
  for (const n of nodes) for (const id of imgIdsIn(n.body || "")) ids.add(id);
  await Promise.all([...ids].map(async (id) => {
    for (const rid of [draftId, regId].filter(Boolean)) {
      const o = await objects.get(rid, id);
      if (o) { objMap.set(id, o); return; }
    }
  }));

  /* 별표ㆍ별지 */
  await Promise.all(nodes.filter((n) => n.annexRef).map(async (n) => {
    const up = project.asset(n.annexRef.newFileId);
    if (up && /\.hwpx?$/i.test(up.name || "")) {
      try {
        const [{ annexXmlFromHwpx, assetBuffer }, { parseXml }] = await Promise.all([
          import("./core/annexhwpx.js?v=20261116a"), import("./core/objects.js?v=20261116a"),
        ]);
        const o = parseXml(await annexXmlFromHwpx(await assetBuffer(up), {
          key: n.legacyNo || "", gubun: n.annexRef.gubun || "별표",
          no: n.annexRef.no || "", title: n.title || "", source: up.name,
        }));
        if (o && o.items.length) { annexes.set(n.id, o); return; }
      } catch { /* 못 읽으면 본디 서식으로 */ }
    }
    const key = n.legacyNo || `${n.annexRef.gubun}${n.annexRef.no}`;
    const rid = n.status === "신설" ? draftId : regId;
    const o = rid ? await objects.getAnnex(rid, key) : null;
    if (o) annexes.set(n.id, o);
  }));
  return { objects: objMap, annexes };
}

async function downloadEdit() {
  const reg = project.activeReg;
  if (!reg) { toast("개정안을 찾지 못했습니다."); return; }
  const t = targetById(reg.targetId) || {};
  const rev = project.current;
  const base = library?.regulations?.find((r) => r.name === t.base) || {};
  const st = M.stats(reg.children || []);
  /* 판 이름은 규정마다 따로 지닌다(revLabel — 작업-1.10 따위). 프로젝트 전체의
     판 이름(v2)은 규정(3종)을 아우른 것이라 규정 하나만 놓고 보면 뜻이 옅다.
     규정 제 것이 있으면 그것을 앞세운다. */
  const label = reg.revLabel ? ` ${reg.revLabel}`
              : (rev?.label ? ` ${rev.label}` : "");
  /* 본문 속 표ㆍ수식과 별표ㆍ별지 서식을 미리 받아 함께 넘긴다 ——
     그러지 아니하면 한 장에 조문 글만 남고 표 자리에는 <img id=…> 라는
     자리표가 그대로 실린다. */
  busy("표와 별표를 모으는 중…");
  const { objects: objMap, annexes } = await gatherForDownload(reg);
  let axAll = 0;
  M.walk(reg.children || [], (n) => { if (n.annexRef) axAll += 1; });
  busy(false);
  const doc = {
    name: `${t.base || reg.title || "규정"} ${t.word || "개정안"}${label}`,
    org: base.org || "", kind: base.kind || "", no: "",
    effective: "",
    stats: st,
    tree: reg.children || [],
    annexTree: [],
    objects: objMap,
    annexes,
    source: `공공측량 규정 개정 편집기 — ${rev?.title || ""}`.trim(),
    copyright: "행정예고를 거치지 아니한 작성 중 문안입니다. "
             + "공식 개정안으로 인용하여서는 아니 됩니다.",
  };
  const safe = doc.name.replace(/[\\/:*?"<>|]/g, "_").slice(0, 90);
  dropFile(new Blob([regHtml(doc, { mode: "both" })],
                    { type: "text/html;charset=utf-8" }), safe + ".html");
  toast(`${doc.name} 을(를) 내려받습니다 — 조 ${st.조}개 · 변경 ${st.변경}개`
        + ` ㆍ 표ㆍ수식 ${objMap.size}개 ㆍ 별표ㆍ별지 ${annexes.size}/${axAll}개.
`
        + `행정예고 전 문안이므로 공식 개정안으로 인용하지 마십시오.`, 5200);
}

async function downloadRef(key) {
  const p = paneOf(key);
  if (!p || !p.doc) { toast("먼저 참조할 규정을 고르십시오."); return; }
  const doc = p.doc;
  const safe = String(doc.name || "규정").replace(/[\\/:*?"<>|]/g, "_").slice(0, 80);

  if (doc.docFile) {
    try {
      const r = await fetch(doc.docFile);
      if (!r.ok) throw new Error("HTTP " + r.status);
      const blob = await r.blob();
      const ext = (doc.docFile.match(/\.[a-z0-9]+$/i) || [".pdf"])[0];
      dropFile(blob, safe + ext);
      toast(`${doc.name} 의 원문 파일을 내려받습니다.`, 3500);
      return;
    } catch (e) {
      toast(`원문 파일을 가져오지 못했습니다 (${e.message}). 색인본으로 냅니다.`, 4500);
    }
  }

  const mode = p.mode || "both";
  const NAME = { orig: "원문", trans: "번역", both: "대역" };
  const hasT = !!(p.doc.hasTrans ?? /transBody/.test(JSON.stringify(doc.tree || []).slice(0, 200000)));
  const tag = hasT ? `, ${NAME[mode] || "대역"}` : "";
  const html = regHtml(doc, { mode });
  dropFile(new Blob([html], { type: "text/html;charset=utf-8" }),
           `${safe}(색인본${tag}).html`);
  const n = (doc.stats && doc.stats["조"]) || 0;
  toast(`${doc.name} 을(를) 색인본으로 내려받습니다${n ? ` — 조 ${n}개` : ""}${tag}.
`
        + `발행처의 원본이 아니라 이 편집기가 색인한 조문으로 지은 것입니다.`, 5200);
}
let importedSeq = 0;                        // 파일로 불러온 규정 id 부여용

/* ---------- 초기화 ---------- */
/* 자료 파일의 지문 —— 담아 둔 작업본과 견주어 어긋남을 가린다 (core/srcfp.js).
   init() 이 곧바로 도므로 선언은 그보다 위에 있어야 한다. */
let fileFp = {};
let staleTargets = [];

init().catch((e) => { console.error(e); toast("초기화 실패: " + e.message, 5000); });

async function init() {
  AUTO.setScope("all");             // 규정(3종)을 한 벌로 담는다 (합치기 1단계)
  library = await FS.loadJSON("data/library.json");
  await loadTargets(FS.loadJSON);   // 개정 대상 등록부 — data/targets.json
  APP = firstTarget();

  const full = library.regulations.filter((r) => r.hasFullText);
  for (const i of [1, 2]) pickers[i] = new RefPicker($(`#refSelect${i}`));
  $("#refCount").textContent = `${full.length}종 색인 / 총 ${library.regulations.length}종`;

  // 개정 대상 — 등록부에 오른 규정을 모두 불러 한 트리에 담는다
  const entries = [];
  for (const t of allTargets()) {
    const meta = full.find((r) => r.name === t.base);
    if (!meta) { console.warn("등록부의 규정을 라이브러리에서 찾지 못했습니다:", t.base); continue; }
    const doc = await loadReg(meta.id);
    let draft = null;
    if (t.draft) {
      try { draft = await FS.loadJSON(t.draft); } catch { /* 초안이 없으면 현행에서 시작 */ }
    }
    entries.push({ target: t, doc, draft, regId: meta.id });
    baseRegIdOf[t.id] = meta.id;
  }
  if (!entries.length) throw new Error("개정 대상 규정을 하나도 불러오지 못했습니다.");
  M.setRootLevel(APP.top);
  project.loadFromTargets(entries);
  /* 파일에서 읽은 자료의 지문을 적어 둔다. 아래에서 담아 둔 작업본을
     이어받으면 그쪽 지문으로 덮이므로, 견주려고 따로도 들고 있는다. */
  fileFp = {};
  for (const e of entries) fileFp[e.target.id] = SRC.fingerprint(e.draft);
  project.srcFp = { ...fileFp };

  const base = { id: baseRegIdOf[APP.id] };
  baseRegId = base.id;
  const baseDoc = await loadReg(base.id);

  $("#refSelect1").innerHTML = buildRefOptions(1);
  $("#refSelect2").innerHTML = buildRefOptions(2);

  buildTrees();

  // 참조 패널 기본값 — ① 개정 대상 현행 규정, ② 목록 첫 묶음의 첫 규정
  $("#refSelect1").value = base.id;
  await setRefDoc("ref1", base.id);
  const second = $("#refSelect2").querySelector("option:not([disabled])");
  if (second) {
    $("#refSelect2").value = second.value;
    await setRefDoc("ref2", second.value);
  }

  project.author = GH.getAuthor();
  detail.setBaseRegId(base.id);
  // 신설 별표의 서식은 개정안 전용 자리에 둔다 (data/objects/<초안 id>/annex)
  for (const e of entries) {
    if (e.draft && e.draft.id) {
      draftRegIdOf[e.target.id] = e.draft.id;
      await loadObjectIndex(e.draft.id);
    }
    await loadObjectIndex(e.regId);      // 규정마다 본문 속 표·수식 목록
  }
  if (draftRegIdOf[APP.id]) detail.setDraftRegId(draftRegIdOf[APP.id]);
  detail.setObjectStore(objects);
  // 비교표도 같은 저장소를 쓴다 — 칸 안에 진짜 표를 끼워 넣으려면 있어야 한다
  compare.setObjectStore(objects, baseRegIdOf);
  detail.setLawResolver((w) => resolveLawWord(w));
  detail.setStdResolver((n) => resolveRegName(n));
  detail.setJoNav({ has: hasArticle, go: gotoArticle,
                    hasAnx: hasAnnex, goAnx: gotoAnnex });
  detail.setMovedNav((jo) => showLegacyArticle(jo));
  try { detail.setAnnexIndex(await FS.loadJSON("data/annex/index.json")); } catch { /* 미리보기 없음 */ }
  loadSharedRefs();
  wire();

  // 창·칸 폭이 바뀌면 본문 속 표를 다시 맞춘다
  let refit = null;
  const doRefit = () => {
    clearTimeout(refit);
    refit = setTimeout(() => fitTable($("#detailBody")), 120);
  };
  window.addEventListener("resize", doRefit);
  new ResizeObserver(doRefit).observe($("#detailBody"));
  // 지난번에 담아 둔 것이 있으면 이어서 작업한다.
  // 처음부터 다시 하려면 [현행으로 초기화] 를 누른다.
  let resumed = null, moved = null;
  try {
    let got = await AUTO.load();
    // 편집기 세 벌이 저마다 담아 두던 것을 한 벌로 옮겨 담는다 (합치기 1단계).
    // 합치고 처음 켤 때 한 번만 도는 일이다 — 빠뜨리면 그동안 고친 것이
    // 화면에서 사라진 것처럼 보인다.
    if (!got) {
      const old = await AUTO.loadSplit(allTargets().map((t) => t.id));
      if (old && old.length) {
        mergeSplitProjects(old);
        moved = old.map((o) => o.id);
        resumed = old[0].at;
      }
    } else if (got.data && got.data.format === "pmproj") {
      project.fromJSON(got.data);
      syncRefLibrary();
      await restorePaneStates();
      resumed = got.at;
    }
  } catch (e) { console.warn("담아 둔 것을 이어받지 못했습니다:", e); }

  /* 앱을 열 때에는 공공측량 작업규정부터 보인다.
     이어받은 프로젝트에 지난번 손대던 규정이 적혀 있어도, 처음 화면은
     늘 첫 규정으로 연다 — 이 편집기의 본디 일감이 작업규정 개정이다. */
  const first = firstTarget();
  if (first && project.regNode(first.id)) {
    project.activeTargetId = first.id;
    editScope = null;
  }

  /* 주소로 규정 하나를 지목할 수 있게 한다 — ?reg=uav
     규정(3종)을 한 벌로 합치면서 review/ · uav/ 로 갈려 있던 주소가 없어졌다.
     그 바람에 '무인비행장치 규정만 보라' 고 건넬 링크가 사라졌으므로 되살린다.
     id(uav)로도, 줄임 이름(무인비행장치 규정)으로도 받는다. */
  const want = new URLSearchParams(location.search).get("reg");
  if (want) {
    const key = decodeURIComponent(want).trim();
    const hit = allTargets().find((t) => t.id === key || t.short === key || t.base === key);
    if (hit && project.regNode(hit.id)) {
      project.activeTargetId = hit.id;
      editScope = hit.id;               // 그 규정에 붙박아 연다
      _bootReg = hit;                   // 트리를 세운 뒤 그리로 데려간다
    } else {
      toast(`주소가 가리키는 규정을 찾지 못했습니다 — ?reg=${esc(key)}`, 5000);
    }
  }

  project.onChange(onProjectChange);
  onProjectChange(project, "");
  if (moved) {
    toast(`편집기 세 벌이 따로 담아 두었던 작업을 한 벌로 옮겨 담았습니다 — `
          + `${moved.map((id) => targetById(id)?.short || id).join(" · ")}
`
          + `규정(3종)이 이제 한 트리에 있습니다.`, 7000);
  } else if (resumed) {
    const at = new Date(resumed);
    /* 담아 둔 작업본이 자료 파일보다 뒤에 있는가.
       이 편집기의 자료는 화면에서만 고치는 것이 아니라 scripts\ 의 연장들이
       data\draft*.json 을 직접 고친다. 그것을 모른 채 옛 작업본을 이어받아
       무엇을 고쳐 내보내면 스크립트로 한 일이 덮인다. */
    const hadFp = project.srcFp && Object.keys(project.srcFp).length;
    staleTargets = hadFp ? SRC.drifted(project.srcFp, fileFp) : [];
    if (!hadFp) {
      /* 지문을 적기 시작한 것보다 앞서 담긴 작업본이다. 파일과 견줄 수가
         없으므로 어긋났다고도 아니라고도 하지 아니한다. 다만 견줄 수
         없다는 사실은 알린다 —— 조용히 넘어가면 옛 상태를 보면서
         최신인 줄 알게 된다. */
      const btn = $('[data-cmd="reload"]');
      if (btn) {
        btn.classList.add("warn");
        btn.title = "이 작업본은 자료 파일과 견줄 수 있는 지문이 없습니다."
                  + " 한 번 눌러 파일의 것으로 맞추면 다음부터는 저절로 가립니다.";
      }
      toast(`지난 작업을 이어서 엽니다 — ${isNaN(at) ? "" : at.toLocaleString("ko-KR")}
`
            + `이 작업본은 자료 파일과 견줄 지문이 없어, 파일이 더 새로운지 `
            + `가릴 수 없습니다. [자료에서 다시 읽기] 를 한 번 누르면 `
            + `다음부터는 저절로 알립니다.`, 9000);
    } else if (staleTargets.length) {
      const names = staleTargets.map((id) => targetById(id)?.short || id).join(" · ");
      toast(`자료 파일이 이 브라우저에 담아 둔 것보다 새롭습니다 — ${names}
`
            + `[자료에서 다시 읽기] 를 누르면 파일의 것으로 갈아 끼웁니다. `
            + `지금 담긴 것은 갈아 끼우기 전에 따로 갈무리합니다.`, 12000);
      const btn = $('[data-cmd="reload"]');
      if (btn) { btn.classList.add("warn"); btn.title = `자료 파일이 더 새롭습니다 — ${names}`; }
    } else {
      toast(`지난 작업을 이어서 엽니다 — ${isNaN(at) ? "" : at.toLocaleString("ko-KR")}
`
            + `처음부터 다시 하려면 [현행으로 초기화] 를 누르세요.`, 5200);
    }
  } else {
    const st = M.stats(project.tree);
    toast(`개정 대상 ${project.regNodes.length}종 · 조문 ${st.조}개를 불러왔습니다.`, 3200);
  }
}

/* ============================================================
   옮겨 담기 — 편집기 세 벌이 따로 담아 두었던 작업을 한 벌로
   ------------------------------------------------------------
   합치고 처음 켤 때 한 번만 돈다. 세 벌 각각에서 '보고 있던 판' 을 꺼내
   지금 트리의 해당 규정 자리에 끼워 넣는다. 판(버전) 계보까지 합치지는
   않는다 — 세 벌의 계보를 하나로 엮으면 어느 판이 어느 판인지 알 수 없게
   되므로, 이어받은 작업을 새 판 하나로 세우고 원본은 남겨 둔다.
   ============================================================ */
function mergeSplitProjects(saved) {
  // 이어받은 작업을 담을 새 판을 세운다 (지금 마지막 판에서 갈라 나온다)
  const v = project.createVersion({
    label: "이어받음",
    title: "편집기 세 벌에서 옮겨 담은 작업",
    switchTo: true,
  });
  if (!v) return false;

  const took = [];
  for (const one of saved) {
    const t = targetById(one.id);
    const reg = project.regNode(one.id);
    if (!t || !reg) continue;
    // 그 편집기가 보고 있던 판의 트리
    const vs = Array.isArray(one.data.versions) ? one.data.versions : [];
    const cur = vs.find((x) => x.id === one.data.currentId) || vs[vs.length - 1];
    if (!cur || !Array.isArray(cur.tree) || !cur.tree.length) continue;

    const tree = JSON.parse(JSON.stringify(cur.tree));
    // 그때의 조문 id 에는 규정 이름표가 없다 — 붙여 준다 (work:a3)
    M.walk(tree, (n) => {
      if (n.id && !String(n.id).startsWith(one.id + ":")) n.id = `${one.id}:${n.id}`;
      n.children = n.children || [];
      n.history = n.history || [];
      if (n.collapsed === undefined) n.collapsed = n.level !== t.top;
    });
    reg.children = tree;
    reg.readonly = false;              // 이어받은 작업은 곧바로 고칠 수 있다
    reg.revLabel = cur.label || "이어받음";
    reg.revTitle = cur.title || "";
    reg.revNote = `편집기 세 벌 시절 ${one.id} 에서 옮겨 담음`;
    took.push(t.short);

    // 참조 규정·서식도 함께 옮긴다 (있으면)
    for (const d of (one.data.refDocs || [])) project.addRefDoc(d);
    Object.assign(project.assets, one.data.assets || {});
  }

  M.renumber(project.tree);
  v.note = took.length ? `옮겨 담은 규정: ${took.join(" · ")}` : "옮겨 온 것 없음";
  project.dirty = true;
  syncRefLibrary();
  return true;
}

/**
 * ③ 개정안 구조 창을 그 규정으로 옮긴다 — ① 창에서 규정을 골랐을 때.
 *
 * 규정(3종)이 이미 한 트리에 있으므로 새로 불러올 것은 없다. 그 규정 줄을
 * 펴서 눈앞에 놓고, 손대는 규정을 그리로 옮긴다. 개정안이 읽기 전용이면
 * (작업규정·성과심사 초안이 그렇다) 그대로 읽기 전용으로 열린다 —
 * 고치려면 [⑂분기] 로 새 판을 만든다.
 */
/* ③ 창이 무엇을 보이는가
     null   ① 에서 고른 규정을 따라간다 (기본)
     "*"    규정(3종)을 모두 편다 — [⊞전체]. 규정을 넘는 이관을 하려면 필요하다
     id     그 규정에 붙박아 둔다 */
let editScope = null;

/** 지금 ③ 창이 보이는 규정 */
function scopedTargetId() {
  if (editScope === "*") return null;
  return editScope || project.activeTargetId;
}

/** 지금 ③ 창에 보일 가지 — 고른 규정의 편·장부터 곧바로 선다 */
function editRoots() {
  const id = scopedTargetId();
  if (!id) return project.tree;
  const reg = project.regNode(id);
  return reg ? reg.children : project.tree;
}

/** ③ 창을 다시 그린다 (트리를 갈아 끼우는 자리는 여기 하나뿐) */
function setEditTree(selId) {
  editTree.setData(editRoots(), selId);
  paintEditHead();
}

/** 창 머리에 어느 규정을 보고 있는지 적는다 */
/* ============================================================
   조각(.pmpart) —— 편ㆍ장ㆍ조 한 덩이를 따로 두고 도로 넣기
   ------------------------------------------------------------
   여럿이 나누어 손볼 때 쓴다. 한 사람은 제2편, 다른 사람은 제5편을 맡아
   고치고 조각만 주고받는다.

   사람이 정한 잣대 —— 번호는 조각에 적힌 것을 그대로 쓰고, 새로 덧붙이는
   것이 아니라 있던 마디를 갈아 끼우며, 별표ㆍ별지도 함께 담아 갱신한다.
   ============================================================ */
function treeMenu(id, x, y) {
  document.querySelector(".ctx-menu")?.remove();
  const node = M.findNode(project.tree, id);
  if (!node) return;
  const reg = project.regNodes.find((r) => M.findNode([r], id));
  const label = node.level === "조"
    ? `제${node.no}조${node.branch ? `의${node.branch}` : ""}`
    : `제${node.no}${node.level}`;
  const menu = document.createElement("div");
  menu.className = "ctx-menu";
  menu.innerHTML = `
    <div class="ctx-head">${esc(label)} ${esc(node.title || "")}</div>

    <button data-x="hwpxOut">한/글로 저장…</button>
    <button data-x="hwpxIn">한/글가져오기…</button>`;
  menu.style.left = Math.min(x, innerWidth - 260) + "px";
  menu.style.top = Math.min(y, innerHeight - 110) + "px";
  document.body.appendChild(menu);
  const away = (e) => {
    if (menu.contains(e.target)) return;
    menu.remove(); document.removeEventListener("mousedown", away, true);
  };
  document.addEventListener("mousedown", away, true);
  menu.addEventListener("click", async (e) => {
    const b = e.target.closest("[data-x]");
    if (!b) return;
    menu.remove(); document.removeEventListener("mousedown", away, true);
    if (b.dataset.x === "hwpxOut") await partToHwpx(node, reg);
    else if (b.dataset.x === "hwpxIn") await partFromHwpx(node, reg);
  });
}

/** 별표ㆍ별지의 원본 한/글 파일을 그대로 내려받는다 */
/**
 * 별표ㆍ별지의 파일 이름 —— 개정안의 번호와 이름으로 짓는다.
 *
 * 원본 파일 이름을 그대로 쓰면 현행 번호가 나온다(「[별표 3]」). 개정안에서
 * 번호가 바뀌었으면(제3호가 제1호로) 바뀐 번호로 내려받아야 무엇을 고친
 * 것인지 알 수 있다. 파일 이름에 못 쓰는 글자는 밑줄로 바꾼다.
 */
function annexFileName(node, ext) {
  const ref = node.annexRef || {};
  const gubun = ref.gubun || "별표";
  const no = String(ref.no || "").trim();
  const head = no ? `[${gubun} ${no}] ` : `[${gubun}] `;
  const name = `${head}${node.title || ""}`.trim()
    .replace(/[\\/:*?"<>|]/g, "_").slice(0, 120);
  return name + (ext || "");
}

async function annexToHwpx(node) {
  const ref = node.annexRef || {};
  /* 바뀐 서식 파일을 올렸으면 그것이 원본을 갈음한다 —— 원본을 내면
     이미 고쳐 둔 것을 못 본 채 또 고치게 된다. */
  const up = project.asset ? project.asset(ref.newFileId) : null;
  if (up && up.data) {
    const a = document.createElement("a");
    a.href = up.data;
    a.download = annexFileName(node, (up.name.match(/\.[a-z0-9]+$/i) || [""])[0]);
    document.body.appendChild(a); a.click(); a.remove();
    toast(`${a.download} 을(를) 내려받습니다 — 올려 두신 서식 파일입니다.`, 5000);
    return;
  }
  const src = ref.hwpx || ref.pdf;
  if (!src) {
    toast("이 별표에는 원본 파일이 딸려 있지 않습니다.", 5000);
    return;
  }
  busy("원본 파일을 가져오는 중…");
  try {
    const r = await fetch(new URL(src, document.baseURI).href, { cache: "no-cache" });
    if (!r.ok) throw new Error(`${r.status} — ${src}`);
    const blob = await r.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = annexFileName(node, (src.match(/\.[a-z0-9]+$/i) || [""])[0]);
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 3000);
    toast(`${a.download} 을(를) 내려받습니다 — 속은 현행 원본 그대로이고,`
      + ` 이름만 개정안의 번호로 붙였습니다.`
      + `${NL}고친 것은 상세 창의 [바뀐 서식 파일] 에 올리십시오.`, 7000);
  } catch (e) {
    toast("원본 파일을 가져오지 못했습니다: " + e.message, 6000);
  } finally { busy(false); }
}
/** 고른 마디만 한/글 문서로 —— 제목과 본문만 담는다 */
async function partToHwpx(node, reg) {
  if (!reg) { toast("이 마디가 어느 규정의 것인지 알 수 없습니다.", 4000); return; }
  /* 별표ㆍ별지는 편집기가 본문을 담고 있지 아니하다 —— 원본 한/글 파일을
     가리킬 뿐이다. 그러므로 그 파일을 그대로 내려받게 한다. */
  if (node.annexRef) { await annexToHwpx(node); return; }
  const label = node.level === "조"
    ? `제${node.no}조${node.branch ? `의${node.branch}` : ""}`
    : `제${node.no}${node.level}`;
  busy("한/글 문서를 짓는 중…");
  try {
    const { buildDraftHwpx } = await import("./core/hwpxdraft.js?v=20261116a");
    const url = new URL("kit/양식/01.개정안/[양식] 규정 개정(안).hwpx", document.baseURI).href;
    /* 마디 하나를 규정인 척 감싸 넘긴다 —— 제목 줄에 어디를 떼어 온
       것인지 적어 두어야 한/글에서 보고도 알 수 있다. */
    const shim = {
      title: `${reg.title || ""} ${label} ${node.title || ""}`.trim(),
      org: reg.org, kind: reg.kind, children: [node],
    };
    const got = await buildDraftHwpx(shim, url, {
      org: reg.org, kind: reg.kind,
      regId: reg.targetId === "work" ? "draft2025"
           : reg.targetId === "review" ? "draftSimsa"
           : reg.targetId === "uav" ? "draftUav" : "",
    });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(got.blob);
    a.download = got.name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 3000);
    toast(`${a.download} 을(를) 내려받습니다 — 조 ${got.조}개`
      + (got.표 || got.수식 || got.그림 ? ` ㆍ 표 ${got.표}개 ㆍ 수식 ${got.수식}개 ㆍ 그림 ${got.그림}개` : "")
      + `${NL}한/글에서 고친 뒤 [한/글가져오기] 로 되받습니다.`, 8000);
  } catch (e) {
    toast("한/글 문서를 짓지 못했습니다: " + e.message, 6000);
  } finally { busy(false); }
}

/** 한/글에서 고친 것을 되받는다 —— 제목과 본문만 갈아 끼운다 */
async function partFromHwpx(node, reg) {
  if (project.isReadonly) { toast("읽기 전용 판입니다.", 4000); return; }
  if (node.annexRef) {
    toast("별표ㆍ별지는 조문이 아니므로 이 길로 되받지 못합니다."
      + `${NL}상세 창의 [바뀐 서식 파일] 에 올리십시오.`, 6000);
    return;
  }
  const input = document.getElementById("filePicker");
  input.value = "";
  input.accept = ".hwpx,.hwp";
  const file = await new Promise((res) => {
    input.onchange = () => res(input.files && input.files[0]);
    input.click();
  });
  input.accept = ".pmproj,.json";
  if (!file) return;
  busy("한/글 문서를 읽는 중…");
  try {
    /* extractLines 는 {lines, kind} 를 돌려준다 —— 배열이 아니다 */
    const got0 = await extractLines(file);
    /* buildAuto 는 조가 다섯 보다 적으면 목차로 보고 조를 하나도 내지
       아니한다 —— 조 하나를 내어 고친 문서가 그러하다. 되받는 것은
       조문임이 분명하므로 조문으로만 읽는다. */
    const built = buildStructure(got0.lines || [], { keepRepeated: true });
    /* 읽어 온 나무에서 조문만 거두어 번호로 짝을 짓는다. 한/글에는 상태ㆍ
       변경 사유ㆍ이력이 실리지 아니하므로 제목과 본문만 가져온다.

       번호는 legacyNo —— 문서에 적힌 것을 쓴다. buildStructure 는 읽은
       자리대로 no 를 다시 매기므로(조 하나만 낸 문서는 제9조가 1이 된다)
       no 로 짝을 지으면 엉뚱한 조를 덮어쓴다. */
    const got = new Map();
    M.walk(built.tree, (x) => {
      if (x.level !== "조") return;
      const m = /^제\s*(\d+)\s*조(?:\s*의\s*(\d+))?/.exec(x.legacyNo || "");
      if (!m) return;
      /* 예전 주고받기본에 붙던 〔조각〕ㆍ〔사유〕ㆍ〔이력〕 줄은 걷어 낸다 */
      const body = String(x.body || "").split(NL)
        .filter((ln) => !/^\s*〔(조각|사유|이력)〕/.test(ln)).join(NL).trim();
      /* 같은 번호가 두 번 나오면 먼저 것을 남긴다 —— 본문 가운데 「제4조를
         준용한다」 처럼 조 번호로 시작하는 줄이 새 조로 읽힐 수 있다. */
      const k = `${+m[1]}/${m[2] ? +m[2] : ""}`;
      if (!got.has(k)) got.set(k, { title: x.title || "", body });
    });
    if (!got.size) {
      /* 무엇을 읽었는지 밝혀 두어야 무엇이 어긋났는지 알 수 있다 */
      const seen = (got0.lines || []).filter((t) => String(t).trim());
      toast(`그 문서에서 조문을 찾지 못했습니다 —— ${got0.kind} 로 읽어 글 ${seen.length}줄.`
        + (seen.length ? `${NL}첫 줄: ${seen[0].slice(0, 40)}` : "")
        + `${NL}「제1조(…)」 처럼 조 번호로 시작하는 줄이 있어야 합니다.`, 8000);
      return;
    }
    const mine = [];
    M.walk([node], (x) => { if (x.level === "조" && x.no) mine.push(x); });
    /* 표ㆍ수식ㆍ그림이 든 조문은 되받지 아니한다 —— 한/글에서는 그것이
       참말 표로 앉으므로, 글로만 읽으면 표가 풀려 본문이 뒤엉킨다. */
    const HASOBJ = /<img\s+id="[\w.-]+"\s*>/;
    const hit = mine.filter((x) => got.has(`${x.no}/${x.branch || ""}`));
    const held = hit.filter((x) => HASOBJ.test(x.body || ""));
    const diff = hit.filter((x) => {
      if (HASOBJ.test(x.body || "")) return false;
      const g = got.get(`${x.no}/${x.branch || ""}`);
      return g.title !== (x.title || "") || g.body !== (x.body || "");
    });
    /* 물음창을 띄우기 전에 「읽는 중」 표시를 끈다 —— 그러지 아니하면
       화면이 회색으로 덮인 채라 아직 읽고 있는 것처럼 보인다. */
    busy(false);
    const ok = await askYesNo(`「${file.name}」 에서 되받습니다`, [
      `그 문서에 조문 ${got.size}개, 이 마디에 ${mine.length}개가 있습니다.`,
      `짝이 맞는 것 ${hit.length}개 가운데 ${diff.length}개가 달라졌습니다.`,
      /* 짝이 하나도 없으면 양쪽 번호를 늘어놓아 무엇이 어긋났는지 보인다 */
      ...(hit.length ? [] : [`그 문서: ${[...got.keys()].map((k) => "제" + k.replace("/", "조의")
        .replace(/조의$/, "조")).slice(0, 8).join(" ㆍ ")}`,
        `이 마디: ${mine.map((x) => `제${x.no}조${x.branch ? "의" + x.branch : ""}`)
          .slice(0, 8).join(" ㆍ ")}`]),
      "제목과 본문만 가져옵니다 —— 상태ㆍ변경 사유ㆍ이력은 지금 것을 그대로 둡니다.",
      ...(held.length ? [`표ㆍ수식ㆍ그림이 든 조문 ${held.length}개는 그대로 둡니다.`] : []),
    ], "되받기");
    if (!ok) return;
    let n = 0;
    const done = project.run(`한/글에서 되받기: ${file.name}`, () => {
      for (const x of diff) {
        const g = got.get(`${x.no}/${x.branch || ""}`);
        x.title = g.title;
        x.body = g.body;

        project.note(x, "수정", `한/글 문서에서 되받음 (${file.name})`, "수정");
        n += 1;
      }
      return n > 0;
    });
    toast((done ? `조문 ${n}개를 되받았습니다. (Ctrl+Z 로 되돌릴 수 있습니다)`
                : "달라진 조문이 없습니다.")
      + (held.length ? `${NL}표ㆍ수식ㆍ그림이 든 조문 ${held.length}개는 그대로 두었습니다.` : ""), 6000);
  } catch (e) {
    toast("한/글 문서를 읽지 못했습니다: " + e.message, 6000);
  } finally { busy(false); }
}
function paintEditHead() {
  const id = scopedTargetId();
  const t = id ? targetById(id) : null;
  const el = document.querySelector(".pane-edit .pane-title");
  if (el) el.textContent = t ? `${t.short} ${t.word} 구조 · 드래그 편집`
                             : "개정안 구조 · 드래그 편집 (규정(3종))";
  const btn = $("#btnScopeAll");
  if (btn) btn.classList.toggle("hidden", editScope === "*");
  paintRevPicker(id);
  paintDocName(id);
}

/* 메뉴바에는 지금 고치고 있는 규정 하나만 적는다.
   규정(3종) 이름을 죄다 늘어놓으면 두 줄로 넘치고, 정작 무엇을 고치는 중인지가
   보이지 않는다. 셋을 다 담고 있다는 것은 ① 창과 [⊞전체] 가 보여 준다. */
function paintDocName(targetId) {
  const el = $("#docName");
  if (!el) return;
  const t = targetId ? targetById(targetId) : null;
  const reg = targetId ? project.regNode(targetId) : null;
  const names = project.regNodes.map((r) => "· " + r.title).join(NL);
  el.textContent = t
    ? `${t.base}${reg && reg.revLabel && !reg.readonly ? `: ${reg.revLabel}` : ""}`
    : `개정 대상 ${project.regNodes.length}종`;
  el.title = t
    ? `개정 대상 ${project.regNodes.length}종 가운데 지금 고치는 규정입니다${NL}${names}`
    : names;
}

/* ============================================================
   규정마다 개정안이 여러 벌일 때 — 그 창에서 고른다
   ------------------------------------------------------------
   연구가 해를 달리하여 나온 규정이 있다. 무인비행장치 측량 작업규정은
   v1(2024년 연구성과) · v2(2025년 연구결과 · 다중센서) 두 벌이다.
   판(버전) 고르개는 규정(3종)을 한꺼번에 갈아 끼우므로, 지금 보고 있는
   규정의 개정안만 고를 수 있게 여기 따로 둔다.

   판마다 규정이 어느 개정안을 담고 있는지는 규정 노드가 revLabel 로
   지니고 있다 (합치기 1단계). 그것을 모아 목록으로 세우고, 고르면 그
   개정안을 담은 판으로 옮겨 간다 — 트리를 건드리지 않으므로 되돌릴 것도
   없다.
   ============================================================ */
function revsOfTarget(targetId) {
  /* 내용이 같은 판은 하나로 접는다 — 판은 규정(3종)을 한꺼번에 담으므로
     한 규정만 놓고 보면 여러 판이 글자 하나 다르지 않을 수 있다.
     (작업규정은 v1·v2·이어받음 세 판에서 같다) */
  const by = new Map();
  for (const v of project.versions) {
    if (v.readonly) continue;          // 기준(현행) 은 개정안이 아니다 — 판 고르개에 있다
    const reg = (v.tree || []).find((n) => M.isRegNode(n) && n.targetId === targetId);
    if (!reg) continue;
    /* 접는 열쇠에 개정안 이름을 함께 넣는다. 갓 갈라 낸 판은 글자 하나
       다르지 않으나 이름이 다르므로(작업-1.01) 고르개에 서야 한다 —— 그러지
       아니하면 [＋개정안] 을 눌러도 고를 것이 늘지 아니한 것처럼 보인다. */
    by.set(regFingerprint(reg) + "|" + (reg.revLabel || v.label), { label: reg.revLabel || v.label,
      title: reg.revTitle || v.title || "", versionId: v.id, versionLabel: v.label });
  }
  return [...by.values()];
}

function paintRevPicker(targetId) {
  const row = $("#editRevRow"), sel = $("#editRevSelect"), note = $("#editRevNote");
  if (!row || !sel) return;
  const revs = targetId ? revsOfTarget(targetId) : [];
  /* 개정안이 한 벌뿐이면 고를 것이 없다. 다만 줄을 통째로 숨기면 [＋개정안]
     단추까지 사라져 새 개정안을 둘 길이 없어진다 —— 고르개와 [이름] 만 숨긴다. */
  row.classList.remove("hidden");
  const solo = revs.length < 2;
  sel.classList.toggle("hidden", solo);
  row.querySelector('[data-cmd="renameRev"]')?.classList.toggle("hidden", solo);
  row.querySelector('[data-cmd="delRev"]')?.classList.toggle("hidden", solo);
  if (solo) {
    sel.innerHTML = ""; sel.dataset.sig = "";   // 옛 목록을 남기지 않는다
    if (note) note.textContent = revs.length ? "개정안 한 벌" : "";
    return;
  }
  const sig = revs.map((r) => r.versionId + "|" + r.label).join("~") + "@" + targetId;
  if (sel.dataset.sig !== sig) {
    sel.dataset.sig = sig;
    /* 같은 이름을 단 판이 둘 이상이면 판 이름을 덧붙여 갈라 준다.
       작업규정은 초안이 한 벌인데, 거기에 용어 통일을 적용한 판이 따로
       있으면 둘 다 'v1 · 개정안 초안(2025)' 이라 무엇이 다른지 알 수 없다. */
    const dup = {};
    for (const r of revs) dup[r.label] = (dup[r.label] || 0) + 1;
    sel.innerHTML = revs.map((r) => {
      const tail = (dup[r.label] > 1 && r.versionLabel !== r.label) ? ` [${esc(r.versionLabel)}]` : "";
      return `<option value="${r.versionId}">${esc(r.label)}`
        + `${r.title ? `: ${esc(r.title)}` : ""}${tail}</option>`;
    }).join("");
  }
  const now = revs.find((r) => r.versionId === project.currentId);
  sel.value = now ? now.versionId : (revs.find((r) => {
    const reg = project.regNode(targetId);
    return reg && r.label === reg.revLabel;
  }) || revs[revs.length - 1]).versionId;
  const cur = revs.find((r) => r.versionId === sel.value);
  if (note) note.textContent = cur && cur.versionLabel !== cur.label ? `판 ${cur.versionLabel}` : "";
}

/**
 * ③ 창을 그 규정의 개정안으로 바꾼다 — ① 창에서 규정을 골랐을 때.
 * 규정 줄은 보이지 않고 그 규정의 편·장부터 선다.
 */
function showTargetInEditTree(targetId) {
  const reg = project.regNode(targetId);
  if (!reg) return false;
  editScope = targetId;                 // 고른 규정에 붙박는다
  reg.collapsed = false;
  project.activeTargetId = targetId;
  const first = (reg.children || [])[0];
  project.select(first ? first.id : null);
  setEditTree(first ? first.id : null);
  const ro = reg.readonly || project.isReadonly;
  toast(`${M.shortLabel(reg)} ${reg.word || "개정안"}을 엽니다`
        + `${ro ? " — 읽기 전용 (고치려면 [⑂분기])" : ""}`, 2600);
  return true;
}

/** 규정(3종)을 모두 편다 — 규정을 넘는 이관을 하려면 둘이 함께 보여야 한다 */
function showAllTargets() {
  editScope = "*";
  for (const r of project.regNodes) r.collapsed = false;
  setEditTree(project.selectedId);
  toast("규정(3종)을 모두 폈습니다 — 규정을 넘어 조문을 끌어 옮길 수 있습니다.", 3000);
}

/**
 * 규정을 넘는 이동(이관) 사유를 묻는다.
 *
 * 규정 안의 이동은 번호만 바뀌지만 규정을 넘으면 근거 법령이 바뀐다.
 * 여기서 적은 사유가 그대로 개정사유서와 개정 전후 비교표의 비고란으로 간다.
 */
async function askTransferReason(info) {
  const what = M.shortLabel(info.node) + (info.node.title ? ` (${info.node.title})` : "");
  const kids = M.countBy(info.node.children || [], "조");
  const got = await askBox("규정을 넘는 이동입니다 —— 이관", [{
    key: "why", label: `${what}${kids ? ` (하위 조 ${kids}개)` : ""}`
      + ` 「${info.fromName}」 → 「${info.toName}」`,
    value: "",
    hint: "왜 옮기는지 —— 개정사유서와 비교표의 비고란으로 그대로 갑니다",
  }]);
  return got ? got.why : null;
}

/* ============================================================
   손대는 규정이 바뀌면 — 참조 창 두 개와 AI 도우미가 따라온다
   ------------------------------------------------------------
   편집기 세 벌일 때에는 화면을 갈아타야 했던 일이다. 이제 트리에서
   조문 하나를 고르면 그 조문의 규정으로 저절로 옮겨 간다.
   ============================================================ */
let _followingTarget = null;
/* 주소(?reg=…)가 지목한 규정 — 트리를 다 세운 뒤 한 번만 그리로 데려간다 */
let _bootReg = null;

async function followActiveTarget() {
  const id = project.activeTargetId;
  if (!id || id === _followingTarget) return;
  const t = targetById(id);
  if (!t) return;
  _followingTarget = id;
  APP = t;

  M.setRootLevel(t.top);
  setWord(t.word);
  setAIRegulation({ name: t.base, work: t.aiWork });

  const regId = baseRegIdOf[id];
  if (regId) {
    baseRegId = regId;
    detail.setBaseRegId(regId);
    await loadObjectIndex(regId);
  }
  detail.setDraftRegId(draftRegIdOf[id] || "");

  // ② 창 묶음 차례가 규정을 따라 다시 선다 (지금 프로파일이 하던 일)
  const keep2 = $("#refSelect2").value;
  $("#refSelect1").innerHTML = buildRefOptions(1);
  $("#refSelect2").innerHTML = buildRefOptions(2);
  pickers[1]?.refresh?.();
  pickers[2]?.refresh?.();
  if (keep2 && $("#refSelect2").querySelector(`option[value="${keep2}"]`)) {
    $("#refSelect2").value = keep2;
  }

  // ① '현행규정' 창은 손대는 규정의 현행본으로 (③ → ① 방향)
  if (regId && paneOf("ref1")?.doc?.id !== regId) {
    $("#refSelect1").value = regId;
    await setRefDoc("ref1", regId);
  } else if (regId) {
    $("#refSelect1").value = regId;
  }
  paintEditHead();      // 창 머리 글자는 paintEditHead 한 곳에서만 적는다
}

/** 어느 규정에 표·수식 색인이 있는지 적어 둔 것 — 한 번만 읽는다.
    null 이면 아직 안 읽었고, {} 이면 명세가 없어 옛 방식으로 돈다는 뜻이다. */
let objManifest = null;

async function objectManifest() {
  if (objManifest) return objManifest;
  try {
    objManifest = await FS.loadJSON("data/objects/manifest.json") || {};
  } catch { objManifest = {}; }
  return objManifest;
}

/** 본문 속 표·수식 XML 목록 — 없으면 조용히 넘어간다.
    명세를 먼저 보고 부른다: 없는 것을 부르면 콘솔이 404 로 뒤덮여
    정작 봐야 할 오류가 묻힌다. */
async function loadObjectIndex(regId) {
  if (objects.index[regId]) return;
  const man = await objectManifest();
  const known = Object.keys(man).length ? man[regId] : { index: true, annex: true };
  if (!known) { objects.setIndex(regId, {}); objects.setAnnexIndex(regId, {}); return; }
  if (known.index) {
    try {
      objects.setIndex(regId, await FS.loadJSON(`data/objects/${regId}/index.json`));
    } catch { objects.setIndex(regId, {}); }
  } else objects.setIndex(regId, {});
  if (known.annex) {
    try {
      objects.setAnnexIndex(regId, await FS.loadJSON(`data/objects/${regId}/annex-index.json`));
    } catch { objects.setAnnexIndex(regId, {}); }
  } else objects.setAnnexIndex(regId, {});
}

async function loadReg(id) {
  if (refCache.has(id)) return refCache.get(id);
  const meta = library.regulations.find((r) => r.id === id);
  if (!meta || !meta.file) throw new Error("규정을 찾을 수 없습니다: " + id);
  let doc;
  try {
    doc = await FS.loadJSON("data/" + meta.file);
  } catch (e) {
    // 저작권이 있는 유료 표준은 색인을 저장소에 올리지 아니한다.
    // 내려받아 쓰는 사람에게는 파일이 없으니, 까닭을 밝혀 준다.
    if (meta.localOnly) {
      // 유료 표준과 연구보고서는 다시 배포할 수 없어 색인을 함께 내지 아니한다.
      // 무엇이라 이를지는 갈래에 따라 다르므로 갈라 적는다.
      const why = meta.kind === "연구보고서"
        ? "발주처 밖으로 내지 아니하는 연구보고서라 이 꾸러미에 담지 않았습니다."
        : "저작권이 있는 유료 표준이라 저장소에 올리지 않았습니다. "
          + "원본을 갖고 있다면 scripts/genintl_iso19157.py 로 다시 색인하십시오.";
      throw new Error(`${meta.name} 은(는) 이 컴퓨터에만 두는 자료입니다 — ${why}`);
    }
    throw e;
  }
  refCache.set(id, doc);
  return doc;
}

/** 참조 패널은 각자 접힘 상태를 따로 가져야 하므로 트리를 복제해 쓴다 */
function cloneForPane(doc) {
  const tree = JSON.parse(JSON.stringify(doc.tree));
  const top = tree[0]?.level || "편";        // 규정의 최상위 단만 펼쳐 둔다
  M.walk(tree, (n) => { n.collapsed = n.level !== top; });
  // 별표·서식 가지를 본문 뒤에 붙인다 (참조용, 통계에는 넣지 않는다)
  if (Array.isArray(doc.annexTree) && doc.annexTree.length) {
    const anx = JSON.parse(JSON.stringify(doc.annexTree));
    M.walk(anx, (n) => { n.collapsed = n.level === "편"; });
    tree.push(...anx);
  }
  return tree;
}

/* ---------- 트리 뷰 ---------- */
let editTree, detail;
let baseRegId = "";               // 지금 손대는 규정의 현행 규정 id
const baseRegIdOf = {};           // 대상 id -> 현행 규정 id  (work -> reg01)
const draftRegIdOf = {};          // 대상 id -> 초안 id       (work -> draft2025)
const refTrees = {};   // key -> TreeView

function buildTrees() {
  editTree = new TreeView($("#editTree"), {
    editable: true,
    onSelect: (id) => project.select(project.selectedId === id ? null : id),
    // 두 번 누르면 현행규정 창에서 그 조문의 현행 조문을 함께 골라 준다
    onDblSelect: (id) => {
      const node = M.findNode(project.tree, id);
      if (node && (node.level !== "조" || !node.legacyNo)) { project.toggleCollapse(id); return; }
      if (project.selectedId !== id) project.select(id);
      syncRefToDraft(id);
    },
    onToggle: (id) => project.toggleCollapse(id),
    // 우클릭 —— 조각으로 따로 저장하거나, 조각을 불러와 그 마디를 바꾼다
    onContext: (id, x, y) => treeMenu(id, x, y),
    /* 규정을 넘는 이동이면 사유를 먼저 묻는다 —— core 의 move 는 동기이고
       화면 물음창은 기다려야 하므로, 여기서 받아 두고 넘긴다. */
    onMove: async (dragId, targetId, pos) => {
      const t = M.findNode(project.tree, targetId);
      const from = project.regionOf(dragId);
      const to = (t && M.isRegNode(t) && pos === "into") ? t : project.regionOf(targetId);
      let reason = "";
      if (from && to && from.id !== to.id) {
        reason = await askTransferReason({
          node: M.findNode(project.tree, dragId),
          fromName: from.title, toName: to.title,
        }) || "";
        if (!reason.trim()) {
          toast("이관 사유를 적지 않아 옮기지 않았습니다.", 4000);
          return;
        }
      }
      project.move(dragId, targetId, pos, { reason });
    },
    onExternalDrop: (payload, targetId, pos) => {
      const pane = paneOf(payload.source);
      if (!pane || !pane.tree) return;
      const node = M.findNode(pane.tree, payload.id);
      if (!node) return;
      project.insertReference(node, pane.doc.name, targetId, pos);
    },
  });

  for (const pane of refPanes) {
    const idx = pane.key === "ref1" ? 1 : 2;
    refTrees[pane.key] = new TreeView($(`#refTree${idx}`), {
      editable: false,
      dragSource: true,
      sourceName: pane.key,
      onSelect: (id) => {
        // 같은 항목을 다시 누르면 선택 해제 (비교 짝 풀기)
        if (pane.selectedId === id) {
          pane.selectedId = null;
          refTrees[pane.key].setSelected(null);
          refreshRefDetail(pane);
          return;
        }
        pane.selectedId = id;
        refTrees[pane.key].setSelected(id);
        refreshRefDetail(pane);
      },
      /* 두 번 누르면 개정안 창에서 짝이 되는 조문을 골라 가운데 조문
         상세에 띄운다. 한 번 누름은 이 창 안에서 고르는 것으로 그친다 ——
         훑어보는 동안 가운데 창이 따라 움직이면 읽던 자리를 잃는다. */
      onDblSelect: (id) => {
        const n = M.findNode(pane.tree, id);
        if (!n || n.level !== "조" || n.annexRef) {
          if (n) { n.collapsed = !n.collapsed; refTrees[pane.key].setData(pane.tree, pane.selectedId); }
          return;
        }
        if (pane.selectedId !== id) {
          pane.selectedId = id;
          refTrees[pane.key].setSelected(id);
          refreshRefDetail(pane);
        }
        syncDraftToRef(pane, id);
      },
      onToggle: (id) => {
        const n = M.findNode(pane.tree, id);
        if (n) { n.collapsed = !n.collapsed; refTrees[pane.key].setData(pane.tree, pane.selectedId); }
      },
    });
  }

  detail = new DetailPanel($("#detailBody"), $("#detailPath"), {
    onApply: (id, patch) => {
      if (project.updateFields(id, patch)) toast("적용했습니다.");
      else toast("변경된 내용이 없습니다.");
    },
    getAsset: (fid) => project.asset(fid),
    onAnnexFile: (id, file) => uploadAnnexFile(id, file),
    resolveCite: (name) => resolveRegName(name),
    /* ISO 19157-1:2023 처럼 「」 없이 맨몸으로 적힌 표준도 잇는다 —
       이름은 library.json 의 nameAlias 가 규정 id 로 풀어 준다 */
    resolveStd: (name) => resolveRegName(name),
    onCite: (id, name, jo, clause) => openInRef2(id, name, jo, clause),
  });
}

async function setRefDoc(key, id) {
  const pane = paneOf(key);
  if (String(id).startsWith("shared:")) {
    const path = String(id).slice(7);
    if (!refCache.has(id)) {
      busy("공유 규정을 내려받는 중…");
      try {
        const doc = await GH.readRef(path);
        doc.id = id;
        doc.sharedFrom = path;
        refCache.set(id, doc);
        if (!library.regulations.some((r) => r.id === id)) {
          library.regulations.push({
            id, name: doc.name, org: doc.org, kind: doc.kind, no: doc.no,
            effective: doc.effective, lang: doc.lang, category: "shared",
            source: "", stats: doc.stats, file: null, hasFullText: true, shared: true,
          });
        }
      } finally { busy(false); }
    }
  }
  pane.doc = await loadReg(id);
  await loadObjectIndex(id);
  pane.tree = cloneForPane(pane.doc);
  pane.selectedId = null;
  refTrees[key]?.setData(pane.tree, null);
  refTrees[key]?.setHighlight([]);
  const s = pane.doc.stats || {};
  const idx = pane.idx;
  const d = pane.doc;
  const head = d.imported
    ? `가져온 파일 · ${d.imported.kind.toUpperCase()}${d.indexMode ? ` · ${d.indexMode} 기준 색인` : ""} · ${d.imported.fileName}`
    : metaLine(d);
  $(`#refMeta${idx}`).innerHTML =
    `${head}<br>${["편", "장", "절", "조"].filter((k) => s[k]).map((k) => `${k} ${s[k]}`).join(" · ")}` +
    (d.annex?.length ? ` · <b>별표·서식 ${d.annex.length}</b>` : "") +
    (d.translated ? ` · <span style="color:var(--green)" title="${esc(d.translated.by || "")}">한글 대역 (치환률 ${Math.round((d.translated.coverage || 0) * 100)}%)</span>` : "")
    // 조문을 공개 API 가 아니라 고시 원문 파일에서 읽은 규정임을 밝힌다
    + (d.textSource ? `<br><span class="mut" title="${esc(d.textSource)}">본문 출처 — 법제처 고시 원문 파일</span>` : "");

  // 번역이 있는 문서에서만 표시 모드 전환을 보여준다
  const modes = $(`#refModes${idx}`);
  modes.classList.toggle("hidden", !d.translated);
  if (!d.translated) pane.mode = "orig";
  refTrees[key].opts.displayMode = pane.mode;
  modes.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.mode === pane.mode));
  refTrees[key]?.setData(pane.tree, null);
  pane.hits = []; pane.hitAt = -1;
  project.setPaneState(key, id, pane.mode);
  pickers[pane.idx]?.syncLabel();
  updateRemoveButtons();
  if (typeof refreshRefDetail === "function") refreshRefDetail(null);
}

/* ============================================================
   본문의 「…」 인용 → 참조규정 창에서 열기
   ============================================================ */
const normName = (s) => String(s || "").replace(/[\s·ㆍ・,()]/g, "");

/** 본문이 인용한 이름이 우리가 가진 규정인가 */
function resolveRegName(name) {
  const n = normName(name);
  /* 「도로법」·「수도법」은 세 글자다. 네 글자 미만을 버리던 탓에 제127조에서
     그 둘만 링크가 걸리지 아니하였다(「하수도법」은 네 글자라 걸렸다).
     이 함수를 부르는 곳은 모두 「」 안의 이름이거나 약칭표의 편 이름이므로
     아무 글이나 들어오지 아니한다. */
  if (n.length < 2) return null;
  // 이름이 바뀐 규정 — 옛 이름으로 한 인용도 잇는다 (scripts/gencites.py 가 만든다)
  for (const [old, id] of Object.entries(library.nameAlias || {})) {
    if (normName(old) === n) return id;
  }
  const pool = library.regulations.filter((r) => r.hasFullText);
  let hit = pool.find((r) => normName(r.name) === n);
  /* 짧은 이름은 담김 맞춤을 쓰지 아니한다 — 「수도법」이 「하수도법」에 담기므로
     라이브러리에 없는 이름이 엉뚱한 규정으로 이어질 수 있다. */
  if (!hit && n.length > 4) {
    hit = pool.find((r) => { const k = normName(r.name); return k.includes(n) || n.includes(k); });
  }
  if (!hit || hit.category === "core") return null;      // 자기 자신은 링크하지 않는다
  return hit.id;
}

/* ---------- 파일 저장에 이어 공유 저장소에도 올리기 ---------- */
/**
 * 파일로 저장한 뒤 같은 내용을 공유 저장소에 올린다.
 * 이미 저장소에 올려 둔 프로젝트일 때만 한다 —
 * 처음 올리는 것은 [공유 저장소] 에서 이름을 정해야 하므로 여기서 하지 않는다.
 */
async function pushToShare() {
  const rm = project.remote;
  if (!rm || !rm.path) return;
  if (!GH.hasToken() || !GH.getConfig().owner) return;
  if (!AUTOPUSH.on) return;

  busy("공유 저장소에 올리는 중…");
  try {
    const who = GH.getAuthor();
    const r = await share.saveTo(rm.path, rm.sha, rm.name, {
      message: `파일 저장에 이어 올림${who ? ` (${who})` : ""}`,
      quiet: true,
    });
    if (r) toast(`공유 저장소에도 올렸습니다 — ${rm.name}\n커밋 ${r.commit.slice(0, 7)}`, 4500);
  } catch (e) {
    if (e.code === "conflict") {
      toast("다른 사람이 먼저 저장했습니다.\n[공유 저장소] 에서 목록을 새로 고친 뒤 다시 올려 주세요.", 7000);
    } else {
      toast(`공유 저장소에 올리지 못했습니다: ${e.message}\n파일 저장은 끝났습니다.`, 7000);
    }
  } finally { busy(false); }
}

/** 툴바의 [적용] — 조문 상세의 편집 폼 내용을 개정안에 반영한다 */
function applyDetail() {
  if (project.isReadonly) {
    toast("읽기 전용 버전입니다. [✎편집] 으로 새 버전을 만든 뒤 고치세요.", 4000);
    return;
  }
  if (!detail.applyNow()) toast("고칠 조문을 먼저 고르세요.", 3000);
}

/** [적용] 단추를 켜고 끈다 */
function syncApplyButton() {
  const b = $("#btnApply");
  if (!b) return;
  const on = !project.isReadonly && detail.canApply();
  b.disabled = !on;
  b.title = project.isReadonly
    ? "읽기 전용 버전입니다. [✎편집] 으로 새 버전을 만든 뒤 고칠 수 있습니다."
    : on
      ? "조문 상세에서 고친 제목·본문·상태·변경 사유를 개정안에 반영합니다."
      : "개정안 트리에서 조문을 하나만 고르면 여기서 바로 반영할 수 있습니다.";
}

/**
 * [✎ 편집 시작] — 읽기 전용 버전을 밑그림 삼아 새 버전을 만들고 이어서 고친다.
 * 기준(현행)과 v1 개정안 초안(2025)은 그대로 남는다.
 */
function startEditing() {
  if (!project.isReadonly) {
    toast(`이미 고칠 수 있는 버전입니다 — ${project.current?.label || ""}`, 3000);
    return;
  }
  const src = project.current;
  const v = project.createVersion({
    fromId: src.id,
    title: `${src.label} ${src.title || ""} 에서 이어 고침`.replace(/\s+/g, " ").trim(),
    switchTo: true,
  });
  if (v) {
    toast(`${v.label} 을(를) 만들어 편집을 시작합니다.
${src.label} 은(는) 그대로 남아 있어 언제든 견줄 수 있습니다.`, 5000);
  }
}

/* ---------- 약칭 법령 인용 (법 제7조, 같은 법 시행령 제8조 …) ---------- */
let lawAlias = null;          // { "법": "공간정보의 구축 및 관리 등에 관한 법률", … }

/**
 * 규정 스스로 정한 약칭을 본문에서 찾아낸다.
 *   「공간정보의 구축 및 관리 등에 관한 법률」(이하 "법"이라 한다)
 * 그리고 '같은 법 시행령·시행규칙'은 그 법 이름에 붙여 만든다.
 */
function buildLawAlias() {
  const map = {};
  const RE = /[「『]([^」』\r\n]{4,60})[」』]\s*\(\s*이하\s*["“']([^"”']{1,12})["”']\s*(?:이)?\s*라\s*한다/g;
  let text = "";
  M.walk(project.base?.tree || project.tree, (n) => {
    if (n.body && text.length < 40000) text += `\n${n.body}`;
  });
  let m;
  while ((m = RE.exec(text))) {
    const full = m[1].trim();
    const alias = m[2].trim();
    if (!map[alias]) map[alias] = full;
  }
  const base = map["법"];
  if (base) {
    map["같은 법"] = base;
    map["같은법"] = base;
    map["같은 법 시행령"] = `${base} 시행령`;
    map["같은법 시행령"] = `${base} 시행령`;
    map["시행령"] = `${base} 시행령`;
    map["영"] = `${base} 시행령`;
    map["같은 법 시행규칙"] = `${base} 시행규칙`;
    map["같은법 시행규칙"] = `${base} 시행규칙`;
    map["시행규칙"] = `${base} 시행규칙`;
    map["규칙"] = `${base} 시행규칙`;
  }
  // 띄어쓰기를 하지 아니한 인용(같은법시행령)도 같은 자리로 보낸다
  for (const k of Object.keys(map)) {
    const bare = k.replace(/\s+/g, "");
    if (!map[bare]) map[bare] = map[k];
  }
  return map;
}

/** 약칭 → {id, name} */
function resolveLawWord(word) {
  if (!lawAlias) lawAlias = buildLawAlias();
  const full = lawAlias[word];
  if (!full) return null;
  const id = resolveRegName(full);
  return id ? { id, name: full } : null;
}

/** 참조규정 창에 그 규정을 띄운다 (조번호가 있으면 그 조문으로 이동) */
async function openInRef2(id, name, joNo = "", clause = "") {
  const pane = paneOf("ref2");
  const sel = $("#refSelect2");
  if (!sel) return;
  if (!pickers[2]?.has(id)) { toast(`「${name}」 은(는) ② 창 목록에 없습니다.`, 4000); return; }

  if (!pane.doc || pane.doc.id !== id) {
    sel.value = id;
    pickers[2]?.syncLabel();
    await setRefDoc("ref2", id);
  }
  const reg = library.regulations.find((r) => r.id === id);
  const where = clause ? jumpRefToClause(pane, clause) : jumpRefTo(pane, joNo);
  toast(`참조규정 창에 열었습니다 — ${reg ? reg.name : name}${where ? ` ${where}` : ""}`, 3500);
}

/** 참조 창에서 표준의 마디 번호(8.3.7)로 이동 —
    국제표준은 '제N조' 가 아니라 점으로 이은 번호로 마디를 가리킨다 */
function jumpRefToClause(pane, clause) {
  if (!clause || !pane.tree) return "";
  let hit = null;
  M.walk(pane.tree, (n) => {
    if (hit) return;
    if (n.clause === clause) hit = n;
  });
  if (!hit) return "";
  expandAncestors(pane.tree, hit.id);
  pane.selectedId = hit.id;
  const view = refTrees[pane.key];
  view.setData(pane.tree, hit.id);
  view.scrollToId?.(hit.id);
  refreshRefDetail(pane);
  return `${clause} ${hit.transTitle || hit.title || ""}`.trim();
}

/** 참조 창에서 제N조로 이동 */
function jumpRefTo(pane, joNo) {
  const no = parseInt(joNo, 10);
  if (!no || !pane.tree) return "";
  let hit = null;
  M.walk(pane.tree, (n) => {
    if (hit || n.annexRef) return;
    if (n.level === "조" && (n.no === no || n.legacyNo === `제${no}조`)) hit = n;
  });
  if (!hit) return "";
  expandAncestors(pane.tree, hit.id);
  pane.selectedId = hit.id;
  const view = refTrees[pane.key];
  view.setData(pane.tree, hit.id);
  view.scrollToId?.(hit.id);
  refreshRefDetail(pane);
  return `제${no}조`;
}

/**
 * 현행규정 창(①)에서 그 조문을 펴 보인다.
 *
 * 개정안 제2조(정의)에는 현행 조문 곳곳에 흩어져 있던 약칭을 거두어 모았다.
 * 본문에 <현행 제5조에서 옮김> 이라 적어 두었고, 그것을 누르면 여기로 온다.
 *
 * @param {string} jo '제5조' · '제5조의2' 처럼 적힌 현행 조 번호
 */
function showLegacyArticle(jo) {
  const pane = paneOf("ref1");
  if (!pane || !pane.tree || !pane.doc) {
    toast("현행규정 창이 열려 있지 않습니다.", 2600);
    return;
  }
  const key = String(jo || "").replace(/\s+/g, "");
  const m = key.match(/^제(\d+)조(?:의(\d+))?$/);
  let hit = null;
  M.walk(pane.tree, (n) => {
    if (hit || n.level !== "조") return;
    // 현행 규정에서는 조 번호가 그대로 no 이다. legacyNo 로도 한 번 더 본다.
    const byNo = m && String(n.no) === m[1]
      && String(n.branch || 0) === String(m[2] || 0);
    if (byNo || String(n.legacyNo || "").replace(/\s+/g, "") === key) hit = n;
  });
  if (!hit) {
    toast(`현행규정에서 ${key} 를 찾지 못했습니다.`, 3000);
    return;
  }
  expandAncestors(pane.tree, hit.id);
  pane.selectedId = hit.id;
  const view = refTrees[pane.key];
  view.setData(pane.tree, hit.id);
  view.scrollToId?.(hit.id);
  refreshRefDetail();
  toast(`현행 ${key} 를 현행규정 창에서 폈습니다.`, 2400);
}

/** 개정안에서 고른 조문의 '현행 조문' 을 현행규정 창에서 함께 골라 준다 */
function syncRefToDraft(draftId, opts = {}) {
  const pane = paneOf("ref1");
  if (!pane || !pane.tree || !pane.doc) return;
  // 현행규정 창이 바탕 규정(핵심규정)일 때에만 짝지어 준다
  if (baseRegId && pane.doc.id !== baseRegId) return;

  const node = M.findNode(project.tree, draftId);
  if (!node) return;
  const key = String(node.legacyNo || "").replace(/\s+/g, "");
  if (!key) {                                   // 신설 조문은 현행에 짝이 없다
    if (!opts.quiet) toast("신설 조문이라 현행 규정에 짝이 되는 조문이 없습니다.", 2600);
    return;
  }

  let hit = null;
  M.walk(pane.tree, (n) => {
    if (hit) return;
    if (String(n.legacyNo || "").replace(/\s+/g, "") === key) hit = n;
  });
  if (!hit) {
    if (!opts.quiet) toast(`현행규정에서 ${key} 를 찾지 못했습니다.`, 2600);
    return;
  }
  if (pane.selectedId === hit.id) return;

  expandAncestors(pane.tree, hit.id);
  pane.selectedId = hit.id;
  const view = refTrees[pane.key];
  view.setData(pane.tree, hit.id);
  view.scrollToId?.(hit.id);
  refreshRefDetail();
}

/**
 * 현행규정 창(①)에서 고른 조문의 '개정안 조문' 을 편집 창에서 함께 골라 준다.
 *
 * syncRefToDraft 의 되짚음이다. 개정안 마디의 legacyNo 가 현행 조 번호를
 * 가리키므로, 현행에서 만든 번호(제N조 · 제N조의M)로 개정안을 훑는다.
 * 짝을 찾으면 project.select 로 가운데 조문 상세까지 함께 바뀐다.
 */
function syncDraftToRef(pane, refId) {
  if (!pane || pane.key !== "ref1" || !pane.tree || !pane.doc) return;
  // 현행규정 창이 바탕 규정일 때에만 짝지어 준다
  if (baseRegId && pane.doc.id !== baseRegId) return;

  const node = M.findNode(pane.tree, refId);
  if (!node || node.level !== "조" || node.annexRef) return;
  const key = String(node.legacyNo || "").replace(/\s+/g, "")
    || `제${node.no}조${node.branch ? `의${node.branch}` : ""}`;

  let hit = null;
  M.walk(project.tree, (n) => {
    if (hit || n.level !== "조") return;
    if (String(n.legacyNo || "").replace(/\s+/g, "") === key) hit = n;
  });
  if (!hit) {                             // 삭제된 조문은 개정안에 짝이 없다
    toast(`개정안에서 ${key} 에 짝이 되는 조문을 찾지 못했습니다.`, 2600);
    return;
  }
  if (project.selectedId === hit.id) return;
  jumpToNode(hit.id);
}

/** 바뀐 별표·별지 서식 파일을 프로젝트에 담는다 */
async function uploadAnnexFile(id, file) {
  if (!file) {                                  // 첨부 떼기
    if (project.setAnnexFile(id, null)) toast("첨부를 뗐습니다.");
    return;
  }
  if (file.size > MAX_MB * 1024 * 1024) {
    toast(`파일이 너무 큽니다 (${(file.size / 1024 / 1024).toFixed(1)}MB).
한 건에 ${MAX_MB}MB 까지 올릴 수 있습니다. 압축하거나 PDF 로 줄여 주세요.`, 6000);
    return;
  }
  busy(`${file.name} 읽는 중…`);
  try {
    const data = await new Promise((res, rej) => {
      const fr = new FileReader();
      fr.onload = () => res(fr.result);
      fr.onerror = () => rej(new Error("파일을 읽지 못했습니다."));
      fr.readAsDataURL(file);                   // 프로젝트에 함께 저장되도록 data: 로 담는다
    });
    const ok = project.setAnnexFile(id, {
      name: file.name,
      mime: file.type || guessMime(file.name),
      size: file.size,
      data,
    });
    if (ok) toast(`올렸습니다 — ${file.name}
프로젝트를 저장하면 파일도 함께 저장되고, 공유 저장소에도 같이 올라갑니다.`, 5000);
  } catch (e) {
    toast("올리지 못했습니다: " + e.message, 5000);
  } finally { busy(false); }
}

const MIME = {
  hwp: "application/x-hwp", hwpx: "application/hwp+zip", pdf: "application/pdf",
  png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", webp: "image/webp", gif: "image/gif",
  xlsx: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
};
const guessMime = (n) => MIME[String(n).split(".").pop().toLowerCase()] || "application/octet-stream";

/** 참조 창 선택 상태에 따라 조문 상세를 갱신 — 둘 다 골랐으면 비교 화면 */
function refreshRefDetail() {
  const items = [];
  const sel = project.selected;
  // 신설 조문은 현행에 짝이 없다 —— 앞서 골라 둔 현행 조문을 나란히 세우면
  // 그것이 이 조문의 현행인 것처럼 읽힌다
  const isNew = !!sel && (sel.status === "신설" || (sel.level === "조" && !sel.legacyNo));

  for (const p of refPanes) {
    if (!p.selectedId || !p.tree || !p.doc) continue;
    if (isNew && p.key === "ref1") continue;
    const node = M.findNode(p.tree, p.selectedId);
    if (!node) continue;
    items.push({
      key: p.key,
      badge: p.key === "ref1" ? "현행규정" : "참조규정및연구보고서",
      node, docName: p.doc.name, docId: p.doc.id,
      trail: M.pathOf(p.tree, p.selectedId).map(M.displayLabel).join(" › "),
      editable: false,
    });
  }

  if (sel) {
    items.push({
      key: "edit",
      badge: "개정안",
      node: sel,
      docName: `${project.current?.label || ""} ${project.current?.title || ""}`.trim(),
      docId: detail.baseRegId,
      trail: M.pathOf(project.tree, sel.id).map(M.displayLabel).join(" › "),
      editable: !project.isReadonly,
    });
  }

  detail.showPanels(items);
  syncApplyButton();
}

/** 본문의 '제○조' 인용 — 그 규정의 트리에서 그 조를 찾는다 */
function findArticle(docId, no) {
  const wanted = Number(no);
  if (!wanted) return null;
  const dig = (ns) => {
    for (const n of ns) {
      if (n.level === "조" && !n.annexRef && Number(n.no) === wanted) return n;
      const got = dig(n.children || []);
      if (got) return got;
    }
    return null;
  };
  const pane = refPanes.find((p) => p.doc && p.doc.id === docId);
  if (pane) return pane.tree ? dig(pane.tree) : null;
  return dig(project.tree);          // 개정안
}

const hasArticle = (docId, no) => !!findArticle(docId, no);

/** 별표·별지 한 건을 찾는다 — 변경 사유의 '별표 41' 을 이을 때 쓴다 */
function findAnnex(docId, gubun, no) {
  const wanted = String(no);
  const dig = (ns) => {
    for (const n of ns) {
      const a = n.annexRef;
      if (a && (a.gubun || "별표") === gubun && String(a.no) === wanted) return n;
      const got = dig(n.children || []);
      if (got) return got;
    }
    return null;
  };
  const pane = refPanes.find((p) => p.doc && p.doc.id === docId);
  if (pane) return pane.tree ? dig(pane.tree) : null;
  return dig(project.tree);
}

const hasAnnex = (docId, gubun, no) => !!findAnnex(docId, gubun, no);

/** 그 별표·별지를 골라 트리에서 보여 준다 */
function gotoAnnex(docId, gubun, no) {
  const node = findAnnex(docId, gubun, no);
  if (!node) { toast(`${gubun} ${no}을(를) 찾지 못했습니다.`, 2400); return; }
  const pane = refPanes.find((p) => p.doc && p.doc.id === docId);
  const open = (tree) =>
    M.pathOf(tree, node.id).forEach((a) => { if (a.id !== node.id) a.collapsed = false; });
  if (pane) {
    open(pane.tree);
    pane.selectedId = node.id;
    refTrees[pane.key].setData(pane.tree, node.id);
    refTrees[pane.key].scrollToId(node.id);
  } else {
    open(project.tree);
    project.select(node.id);
    setEditTree(node.id);
    editTree.scrollToId(node.id);
  }
  refreshRefDetail();
  toast(`${gubun} ${no}(으)로 옮겼습니다 — ${node.title || ""}`, 2200);
}

/** 그 조문을 골라 트리에서 보여 준다 */
function gotoArticle(docId, no) {
  const node = findArticle(docId, no);
  if (!node) { toast(`제${no}조를 찾지 못했습니다.`, 2400); return; }
  const pane = refPanes.find((p) => p.doc && p.doc.id === docId);
  const open = (tree) =>
    M.pathOf(tree, node.id).forEach((a) => { if (a.id !== node.id) a.collapsed = false; });
  if (pane) {
    open(pane.tree);
    pane.selectedId = node.id;
    refTrees[pane.key].setData(pane.tree, node.id);
    refTrees[pane.key].scrollToId(node.id);
  } else {
    open(project.tree);
    project.select(node.id);
    setEditTree(node.id);
    editTree.scrollToId(node.id);
  }
  refreshRefDetail();
  toast(`제${no}조로 옮겼습니다 — ${node.title || ""}`, 2200);
}

/** 참조 창에서 고른 조문을 푼다 — 비교 짝을 풀 때 쓴다 */
function clearPaneSel(key) {
  const pane = paneOf(key);
  if (!pane) return;
  pane.selectedId = null;
  refTrees[key]?.setSelected(null);
  refreshRefDetail();
}

/** 개정안에서 고른 조문을 푼다 */
function clearDraftSel() {
  project.select(null);
  editTree.setSelected(null);
  refreshRefDetail();
}

/** 어디서 골랐든 조문 상세를 다시 그린다 */
const refreshDetail = () => refreshRefDetail();

/* ---------- 상태 반영 ---------- */
let autosaveAt = "";               // 마지막으로 담은 시각 (화면에 보인다)

/** 고칠 때마다 부르되 잦은 호출은 묶는다 */
const autosaveNow = AUTO.debounced(() => {
  autosaveAt = new Date().toTimeString().slice(0, 5);
  const el = document.getElementById("stSaved");
  if (el && !project.remote) el.textContent = `자동 저장됨 · ${autosaveAt}`;
  return project.toJSON();
});

function onProjectChange(p, msg) {
  // 주소(?reg=…)가 지목한 규정으로 한 번만 데려간다 — 트리가 다 선 뒤라야 한다
  if (_bootReg) {
    const go = _bootReg;
    _bootReg = null;
    if (showTargetInEditTree(go.id)) return;   // 그 안에서 다시 이 함수를 부른다
  }
  // 고른 조문이 다른 규정이면 참조 창과 부르는 말이 그리로 따라간다
  followActiveTarget().catch((e) => console.warn("규정 따라가기:", e));
  editTree.opts.editable = !p.isReadonly;
  setEditTree(p.selectedId);
  editTree.scrollToSelected();

  // 버전 선택기
  const vs = $("#versionSelect");
  const want = p.versions.map((v) => `${v.id}|${v.label}|${v.title || ""}`).join("~");
  if (vs.dataset.sig !== want) {
    vs.dataset.sig = want;
    vs.innerHTML = p.versions.map((v) =>
      `<option value="${v.id}">${v.label}${v.readonly ? " (읽기 전용)" : ""}${v.title ? `: ${v.title}` : ""}</option>`).join("");
  }
  vs.value = p.currentId;
  $(".pane-edit .pane-head").classList.toggle("ro", p.isReadonly);
  $("#editHint").textContent = "노드를 끌어 위치를 바꾸면 조 번호가 자동으로 다시 매겨집니다.";
  updateFilterCounts();
  // [✎ 편집 시작] 은 읽기 전용일 때만 — 설명은 툴팁으로
  const be = $("#btnStartEdit");
  be.classList.toggle("hidden", !p.isReadonly);
  be.title = p.isReadonly
    ? [`${p.current?.label || ""} ${p.current?.title || ""} 은(는) 읽기 전용입니다.`.trim(),
       "[✎편집] 을 누르면 이 버전을 밑그림 삼아 새 버전을 만들고 이어서 고칩니다.",
       "원본은 그대로 남아 언제든 견줄 수 있습니다. (Ctrl+E)"].join("\n")
    : "";

  const st = M.stats(p.tree);
  const anx = [st.별표 ? `별표 ${st.별표}` : "", st.별지 ? `별지 ${st.별지}` : ""].filter(Boolean).join(" · ");
  /* 머리 둘째 줄에 홀로 서므로 무엇을 센 것인지 앞에 밝힌다 —
     「요약:」 이 없으면 그저 숫자 늘어놓은 줄로 보인다. */
  $("#editStats").textContent =
    `요약: ${p.current ? p.current.label + ": " : ""}편 ${st.편} · 장 ${st.장}${st.절 ? ` · 절 ${st.절}` : ""} · 조 ${st.조}` +
    `${anx ? ` · ${anx}` : ""} · 변경 ${st.변경}`;
  $("#stCount").textContent = `편 ${st.편} / 장 ${st.장} / 조 ${st.조}${anx ? ` / ${anx}` : ""} · 변경 ${st.변경}`;
  scheduleValidate();
  $("#dirty").classList.toggle("hidden", !p.dirty);
  // 편집 내용은 이 브라우저에 자동으로 담긴다 (adapters/autosave.js).
  // 예전에는 고친 것이 없으면 한 번도 저장한 적이 없어도 '저장됨' 이라 적어
  // 오해를 불렀다. 이제는 마지막으로 담은 시각을 적는다.
  autosaveNow();
  $("#stSaved").textContent = p.remote
    ? `${p.dirty ? "◍ 서버와 다름" : "✓ 서버 저장됨"} · ${p.remote.name}${p.remote.atCommit ? ` (${p.remote.atCommit} 시점)` : ""}`
    : (autosaveAt ? `자동 저장됨 · ${autosaveAt}` : "이 브라우저에 자동으로 담습니다");

  const sel = p.selected;
  if (sel) {
    const trail = M.pathOf(p.tree, sel.id).map(M.shortLabel).join(" › ");
    $("#stSel").textContent = `선택: ${trail}` +
      (sel.children.length ? ` · 하위 ${M.flatten([sel]).length - 1}` : "");
  } else {
    $("#stSel").textContent = "선택 없음";
  }
  // 현행규정·참조규정과 개정안의 선택을 모아 한 번에 그린다
  refreshRefDetail();

  $('[data-cmd="undo"]').disabled = !p.canUndo;
  $('[data-cmd="redo"]').disabled = !p.canRedo;

  if (msg) {
    $("#stMsg").textContent = msg;
    clearTimeout(onProjectChange._t);
    onProjectChange._t = setTimeout(() => ($("#stMsg").textContent = ""), 3200);
  }
}

/* ---------- 정합성 검증 요약 (상태바) ---------- */
let _vTimer = null;
function scheduleValidate() {
  clearTimeout(_vTimer);
  _vTimer = setTimeout(() => {
    try {
      const { summary } = validator.run();
      const el = $("#stValid");
      el.className = "stv " + (summary.오류 ? "err" : summary.경고 ? "warn" : "ok");
      el.textContent = summary.오류 ? `검증: 오류 ${summary.오류} · 경고 ${summary.경고}`
        : summary.경고 ? `검증: 경고 ${summary.경고} · 정보 ${summary.정보}`
        : `검증: 이상 없음`;
      el.title = "F5 — 정합성 검증 자세히 보기";
      el.onclick = () => doCommand("validate");
    } catch { /* 검증 실패는 조용히 무시 */ }
  }, 400);
}

/* ---------- 이벤트 결선 ---------- */
function wire() {
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-cmd]");
    if (b && !b.disabled) doCommand(b.dataset.cmd);
  });

  // 메뉴바 판 고르개는 규정(3종)을 한꺼번에 옮긴다 (규정 하나만 옮기려면 ③ 창의 개정안 고르개)
  $("#versionSelect").addEventListener("change", (e) => project.switchVersion(e.target.value));
  // 그 규정의 개정안 고르개 — 그 개정안을 담은 판으로 옮겨 간다
  $("#editRevSelect").addEventListener("change", (e) => {
    const v = project.version(e.target.value);
    if (!v) return;
    // 그 규정만 옮긴다 — 나머지 규정은 보던 판을 그대로 본다
    project.switchTargetVersion(scopedTargetId(), v.id);
    const t = targetById(scopedTargetId());
    const reg = project.regNode(scopedTargetId());
    toast(`${t ? t.short + " " : ""}${reg?.revLabel || v.label} 개정안을 엽니다`
          + `${reg?.revTitle ? ` — ${reg.revTitle}` : ""}`, 3200);
  });

  // 개정안 창 하단 — 수정·신설만 골라 보기
  for (const b of document.querySelectorAll(".edit-foot .flt")) {
    b.addEventListener("click", () => {
      const key = b.dataset.flt || "";
      applyEditFilter(key === editFilter ? "" : key);   // 다시 누르면 풀린다
    });
  }

  for (const pane of refPanes) {
    const idx = pane.idx;
    $(`#refSelect${idx}`).addEventListener("change", async (e) => {
      // 색인 파일이 없는 규정이 있다 — 저작권 때문에 빼고 배포한 것이 그러하다.
      // 까닭을 알리고 고르기를 되돌린다. 잡지 아니하면 콘솔에만 남고 창이
      // 앞 규정을 그대로 보여 주어 눌러도 아무 일이 없는 것처럼 보인다.
      const before = pane.doc?.id || "";
      try {
        await setRefDoc(pane.key, e.target.value);
      } catch (err) {
        toast(err.message || "규정을 읽지 못하였습니다.");
        if (before) e.target.value = before;
        return;
      }
      $(`#refSearch${idx}`).value = "";
      $(`#refHit${idx}`).textContent = "";
      // ① 창에서 개정 대상 규정을 고르면 ③ 창이 그 규정의 개정안으로 옮겨 간다
      if (idx === 1) {
        const tid = e.target.selectedOptions[0]?.dataset.target;
        if (tid) showTargetInEditTree(tid);
      }
    });
    $(`#refSearch${idx}`).addEventListener("input", () => runRefSearch(pane));
    $(`#refSearch${idx}`).addEventListener("keydown", (e) => {
      if (e.key !== "Enter") return;
      e.preventDefault();
      stepRefHit(pane, e.shiftKey ? -1 : 1);
    });
    $(`#refModes${idx}`).addEventListener("click", (e) => {
      const b = e.target.closest("[data-mode]");
      if (!b) return;
      pane.mode = b.dataset.mode;
      $(`#refModes${idx}`).querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b));
      refTrees[pane.key].opts.displayMode = pane.mode;
      refTrees[pane.key].setData(pane.tree, pane.selectedId);
      refTrees[pane.key].setHighlight(pane.hits);
      project.setPaneState(pane.key, pane.doc?.id, pane.mode);
    });
  }

  $("#centerSearch").addEventListener("input", () => runCenterSearch());
  $("#centerSearch").addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    e.preventDefault();
    stepCenterHit(e.shiftKey ? -1 : 1);
  });

  document.addEventListener("keydown", onKey);
  setupSplitters();
  setupRefSplitter();
  setRef2Visible(true);

  // 나갈 때 묻지 아니한다 — 자동으로 담기므로 잃을 것이 없다.
  // 다만 담는 중이면 마무리한다.
  window.addEventListener("pagehide", () => { AUTO.save(project.toJSON()); });
}

function onKey(e) {
  const inField = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName);
  const mod = e.ctrlKey || e.metaKey;

  if (mod && e.shiftKey && e.key.toLowerCase() === "v") { e.preventDefault(); doCommand("branch"); return; }
  if (e.key === "F5") { e.preventDefault(); doCommand("validate"); return; }
  if (mod && e.key.toLowerCase() === "i") { e.preventDefault(); doCommand("ai"); return; }
  if (mod && e.key.toLowerCase() === "e") { e.preventDefault(); doCommand("startEdit"); return; }
  if (mod && e.key.toLowerCase() === "h") { e.preventDefault(); doCommand("history"); return; }
  if (mod && e.key.toLowerCase() === "d") { e.preventDefault(); doCommand("compare"); return; }
  if (mod && e.key.toLowerCase() === "f") { e.preventDefault(); $("#centerSearch").focus(); return; }
  // 편집 내용은 자동으로 담기므로 Ctrl+S 는 파일로 꺼내는 일을 맡는다
  if (mod && e.key.toLowerCase() === "s") { e.preventDefault(); doCommand("export"); return; }
  if (mod && e.key.toLowerCase() === "g") { e.preventDefault(); doCommand("share"); return; }

  if (mod && e.key.toLowerCase() === "z") { e.preventDefault(); doCommand("undo"); return; }
  if (mod && (e.key.toLowerCase() === "y" || (e.shiftKey && e.key.toLowerCase() === "z"))) {
    e.preventDefault(); doCommand("redo"); return;
  }
  if (mod && e.key.toLowerCase() === "n") {
    e.preventDefault(); doCommand(e.shiftKey ? "addChild" : "addSibling"); return;
  }
  if (inField) return;

  if (e.key === "Tab") { e.preventDefault(); doCommand(e.shiftKey ? "promote" : "demote"); return; }
  if (e.altKey && e.key === "ArrowUp") { e.preventDefault(); doCommand("moveUp"); return; }
  if (e.altKey && e.key === "ArrowDown") { e.preventDefault(); doCommand("moveDown"); return; }
  if (e.key === "Delete") { e.preventDefault(); doCommand("del"); return; }
  if (e.key === "ArrowUp" || e.key === "ArrowDown") { e.preventDefault(); moveCursor(e.key === "ArrowDown" ? 1 : -1); return; }
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
    const sel = project.selected;
    if (sel && sel.children.length) {
      const want = e.key === "ArrowLeft";
      if (sel.collapsed !== want) { e.preventDefault(); project.toggleCollapse(sel.id); }
    }
  }
}

function moveCursor(dir) {
  const visible = [];
  (function rec(list) {
    for (const n of list) { visible.push(n.id); if (n.children.length && !n.collapsed) rec(n.children); }
  })(project.tree);
  const i = visible.indexOf(project.selectedId);
  const j = Math.max(0, Math.min(visible.length - 1, (i < 0 ? 0 : i + dir)));
  project.select(visible[j]);
}

async function doCommand(cmd) {
  switch (cmd) {
    case "addSibling": {
      const sel = project.selected;
      const lv = sel ? sel.level : "편";
      project.addNode(lv, "sibling");
      break;
    }
    case "addChild": {
      const sel = project.selected;
      if (!sel) { project.addNode("편", "sibling"); break; }
      const idx = M.levelIndex(sel.level);
      if (idx >= M.LEVELS.length - 1) { toast("조 아래에는 하위 항목을 둘 수 없습니다."); break; }
      project.addNode(M.LEVELS[idx + 1], "child");
      break;
    }
    case "promote": project.promote(); break;
    case "demote": project.demote(); break;
    case "moveUp": project.moveVertical(-1); break;
    case "moveDown": project.moveVertical(1); break;
    case "del": {
      const sel = project.selected;
      if (!sel) break;
      const cnt = M.flatten([sel]).length - 1;
      if (cnt > 0 && !await askYesNo(`${M.shortLabel(sel)} 을(를) 지웁니다`,
        [`하위 ${cnt}개 항목이 함께 지워집니다.`, "Ctrl+Z 로 되돌릴 수 있습니다."],
        "지우기")) break;
      project.remove();
      break;
    }
    case "undo": project.undo(); break;
    case "redo": project.redo(); break;

    case "compare": {
      if (project.versions.length < 2) { toast("비교할 버전이 하나뿐입니다. 새 버전을 만드세요.", 4000); break; }
      // 지금 보고 있는 규정의 개정안을 그 규정의 현행과 견준다
      compare.open(null, null, scopedTargetId());
      break;
    }
    case "versions": versions.open(); break;
    case "history": history.open(); break;
    case "mindmap": mindmap.open(); break;
    /* [✦AI] 는 화면 가운데 큰 창으로 띄운다. 개정안 창 아래 붙박이(#aiDock)에
       붙이면 화면이 좁을 때 접혀 보이지 아니하여, 눌러도 뜨지 아니한 줄 안다.
       [보고서] 가 쓰던 길(popup)을 그대로 쓴다. */
    case "ai": ai.open(null, { popup: true }); break;
    case "startEdit": startEditing(); break;
    case "apply": applyDetail(); break;
    case "validate": validator.open(); break;
    case "share": await share.open(); await loadSharedRefs(); updateRemoveButtons(); break;
    case "addRef2": setRef2Visible(true); break;
    case "closeRef2": setRef2Visible(false); break;
    case "openFile1": await importFileIntoPane(paneOf("ref1")); break;
    case "openFile2": await importFileIntoPane(paneOf("ref2")); break;
    case "printRef1": printPane("ref1"); break;
    case "printRef2": printPane("ref2"); break;
    case "dlRef1": await downloadRef("ref1"); break;
    case "dlRef2": await downloadRef("ref2"); break;
    case "dlEdit": await downloadEdit(); break;
    case "shareRef1": await shareImported(paneOf("ref1")); break;
    case "shareRef2": await shareImported(paneOf("ref2")); break;
    case "clearSel1": clearPaneSel("ref1"); break;
    case "clearSel2": clearPaneSel("ref2"); break;
    case "clearSelEdit": clearDraftSel(); break;
    case "delRef1": removeImported(paneOf("ref1")); break;
    case "delRef2": removeImported(paneOf("ref2")); break;
    case "prev1": stepRefHit(paneOf("ref1"), -1); break;
    case "next1": stepRefHit(paneOf("ref1"), 1); break;
    case "prev2": stepRefHit(paneOf("ref2"), -1); break;
    case "next2": stepRefHit(paneOf("ref2"), 1); break;
    case "branch": {
      const src = project.current;
      const got = await askBox("새 버전 만들기", [{
        key: "title", label: "새 버전 설명",
        value: `${src ? src.label : ""} 에서 분기`,
        hint: "무엇을 달리 해 보는 판인지 적습니다",
      }]);
      if (!got) break;
      const v = project.createVersion({ title: (got.title || "").trim() });
      if (v) toast(`${v.label} 을(를) 만들었습니다. 이제 ${v.label} 을(를) 편집합니다.`, 3000);
      break;
    }

    // 편집 내용은 자동으로 담기므로 '저장' 단추는 두지 아니한다.
    // 이 브라우저 밖으로 꺼낼 때에만 파일을 만든다 — 남에게 넘기거나 갈무리할 때.
    /* 보고서 한 벌 — 개정(안)·별표및별지모음·개정사유서·신구대조표를 zip 으로.
     *
     * HWPX 는 브라우저에서 만들 수 없다. 손으로 조립한 꾸러미는 한/글이
     * '손상된 파일' 로 보므로(forms_hwp.py 주석) 한/글에게 저장을 맡겨야 하고,
     * 그것은 이 컴퓨터의 python scripts/genreport.py 가 한다. 여기서는 그렇게
     * 만들어 둔 꾸러미를 내려받는다 — 언제 만든 것인지 함께 알린다. */
    /* 상단 [보고서] 는 곧바로 짓지 아니하고 AI 창을 팝업으로 띄운다.
       웹에 올렸을 때 보고서를 짓는 자리가 그 창이기 때문이다 — 무엇이 담기는지
       읽고 누르게 하려는 것이다. 실제로 짓는 것은 아래 reportRun 이다. */
    case "report": ai.open(null, { popup: true }); break;

    case "reportRun": {
      /* 누르는 그 자리에서 지금 편집 상태로 새로 짓는다.
         여태는 미리 만들어 둔 zip 을 내려받기만 하여, 만든 날 뒤에 고친 것이
         하나도 담기지 아니하였다 (날짜가 여러 날 뒤처져 있었다).
         한/글(HWPX)만은 브라우저가 만들 수 없어 genreport.py 로 남는다 —
         꾸러미 안 읽어보기.txt 에 그렇게 적어 둔다.

         담는 것은 지금 ③ 창이 보이는 규정 하나뿐이다. 규정(3종)을 다 담으면
         3MB 가 넘어 무엇을 보라는 것인지 흐려진다. [⊞전체] 로 셋을 펼쳐 둔
         때에만 (scopedTargetId() 가 null 이다) 규정(3종)을 함께 담는다. */
      const only = scopedTargetId();
      const onlyName = only ? (project.regNode(only)?.short || "") : "";
      busy(`${onlyName || "개정 대상 규정(3종)"} 보고서를 작성 중…`);
      try {
        const { buildReport } = await import("./ui/report.js?v=20261116a");
        const r = await buildReport(project, { targetId: only });
        const url = URL.createObjectURL(r.blob);
        const a = document.createElement("a");
        a.href = url; a.download = r.name;
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 4000);
        toast(`보고서를 새로 지어 내려받습니다 — ${r.name}
규정 ${r.regs}종 · ${(r.blob.size / 1024 / 1024).toFixed(1)} MB
${r.items.join(" · ")}
이것은 웹에서 지은 HTML·XLSX 한 벌입니다. Form 폴더의 양식을 그대로 입힌
한/글(HWPX) 한 벌이 필요하면 그 PC 에서 다음을 돌리십시오 —
  python scripts/genreport_hwpx.py --reg <규정> --out <폴더>`, 11000);
      } catch (e) {
        console.warn("보고서:", e);
        toast(`보고서를 짓지 못했습니다 — ${e.message}`, 7000);
      } finally { busy(false); }
      break;
    }

    /* 불러오기 —— 내 컴퓨터의 .pmproj 를 연다.

       여는 것은 지금 작업본을 통째로 갈아 끼우는 일이다. 자동저장에 담긴
       것도 그 파일의 것으로 덮이므로, 무엇이 사라지는지 밝히고 묻는다.
       공유 저장소에서 여는 길(ui/share.js)과 같은 자리를 쓴다. */
    case "import": {
      try {
        const got = await FS.openProject();
        const data = got && got.data;
        if (!data || data.format !== "pmproj" || !Array.isArray(data.versions)) {
          toast("이 파일은 개정안 작업본(.pmproj)이 아닙니다.", 5000);
          break;
        }
        const vs = data.versions.length;
        const when = data.savedAt ? fmtDate(data.savedAt.slice(0, 10)) : "";
        const ok = await askYesNo(`「${got.name}」 을(를) 엽니다`, [
          `판 ${vs}개${when ? ` · ${when} 에 저장한 것` : ""}`,
          "지금 이 브라우저에서 고치던 것은 이 파일의 것으로 갈립니다.",
          "이어서 하려면 먼저 [내보내기] 로 갈무리해 두십시오.",
        ], "열기");
        if (!ok) break;
        project.fromJSON(data);
        project.remote = null;
        project.author = GH.getAuthor();
        syncRefLibrary();
        restorePaneStates();
        project.dirty = false;
        project.emit(`${got.name} 을(를) 열었습니다.`);
        $("#editRevSelect").dataset.sig = "";
        paintEditHead();
        toast(`${got.name} 을(를) 열었습니다 — 판 ${vs}개`, 4000);
      } catch (err) {
        if (err && err.name !== "AbortError" && err.message !== "취소") {
          toast("불러오기 실패: " + err.message, 5000);
        }
      }
      break;
    }
    case "export": {
      try {
        const payload = project.toJSON();
        const mb = JSON.stringify(payload).length / 1024 / 1024;
        const r = await FS.saveProject(payload, { forceDialog: true });
        const extra = `버전 ${project.versions.length}개`
          + (project.refDocs.length ? ` · 참조 규정 ${project.refDocs.length}건` : "")
          + ` · ${mb.toFixed(1)} MB`;
        toast(`내보냈습니다 — ${r.name}
${extra}` + (r.warning ? `
${r.warning}` : ""),
              r.warning ? 9000 : 4000);
        await pushToShare();
      } catch (err) {
        if (err && err.name !== "AbortError") toast("내보내기 실패: " + err.message, 5000);
      }
      break;
    }

    case "scopeAll": showAllTargets(); break;

    /* 개정안 이름 바꾸기 — 판 이름은 규정(3종)을 아우른 것이라 규정 하나만
       놓고 보면 뜻이 없다. 작업규정으로는 둘째 판인데 판 이름이 v4 인 일이
       생긴다. 규정마다 지닌 제 이름을 고친다. */
    /* 개정안 한 벌 더 두기 —— 판을 갈라 내고, 지금 보고 있는 규정의
       개정안 이름을 한 칸 올린다(작업-1.01 → 작업-1.02). 판 이름(v1ㆍv2)은
       규정(3종)을 아우른 것이라 규정 하나만 놓고 보면 뜻이 없으므로,
       고르개에는 규정마다의 이름이 선다. */
    case "addRev": {
      const tid = scopedTargetId();
      if (!tid) { toast("규정을 먼저 고르십시오.", 3000); break; }
      const short = targetById(tid)?.short || "";
      const got = await askBox(`${short} 개정안을 한 벌 더 두기`, [
        { key: "title", label: "무엇이 달라지는지 적으십시오",
          value: `${short} 개정안`, hint: "보기 — 용어를 다시 다듬은 안" },
      ]);
      if (!got) break;
      const title = got.title || `${short} 개정안`;
      /* 이름은 **판을 갈라 내기 전에** 세어 둔다. createVersion 이
         activeTargetId 를 보고 한 칸 올려 두는데, 그 뒤에 다시 세면 그것까지
         쓰인 것으로 잡혀 작업-1.01 을 건너뛰고 작업-1.02 가 된다. */
      const used = [];
      for (const ov of project.versions) {
        const r = (ov.tree || []).find((n) => M.isRegNode(n) && n.targetId === tid);
        if (r && r.revLabel) used.push(r.revLabel);
      }
      const nextLabel = nextRevLabel(verPrefixOf(tid), used);
      const v = project.createVersion({ title: title.trim() });
      if (!v) { toast("개정안을 새로 두지 못하였습니다.", 3500); break; }
      const reg = (v.tree || []).find((n) => M.isRegNode(n) && n.targetId === tid);
      if (reg) project.renameRev(tid, v.id, nextLabel, title.trim());
      $("#editRevSelect").dataset.sig = "";      // 목록을 다시 세운다
      paintEditHead();
      toast(`${short} 개정안 ${reg?.revLabel || v.label} 을(를) 두었습니다.`, 3500);
      break;
    }
    /* 개정안 지우기 —— 개정안은 판에 담겨 있으므로 판을 지우는 일이다.
       판 하나에 규정(3종)의 개정안이 함께 들었으니 다른 규정의 것도 사라진다.
       무인비행장치는 2024년 판과 2025년 판이 서로 다른 판에 담겨 있어
       한 판을 지우면 한 해치가 통째로 없어진다 —— 그 일을 겪었으므로
       무엇이 사라지는지 낱낱이 보이고 묻는다. */
    /* 고른 개정안 하나를 한/글 개정(안) 문서로.

       꾸러미에 든 양식(kit/양식/01.개정안)에 글만 갈아 끼운다. 신구대조표를
       짓는 길(core/hwpxcompare.js)과 같은 방식이고, 파이썬 쪽
       formdocs.build_draft 와 같은 차례로 얹으므로 [한글문서만들기.bat] 이
       지은 것과 같아진다.

       별표ㆍ별지와 표ㆍ수식은 담지 아니한다 —— 그것까지 온전히 담으려면
       개체 XML 을 다시 짜야 하고, 그 일은 [보고서] 꾸러미의 도구가 한다. */
    case "revHwpx": {
      const tid = scopedTargetId();
      if (!tid) { toast("규정을 먼저 고르십시오.", 3000); break; }
      const vid = $("#editRevSelect")?.value || project.currentId;
      const ver = project.version(vid) || project.current;
      const reg = (ver?.tree || []).find((n) => M.isRegNode(n) && n.targetId === tid);
      if (!reg) { toast("이 판에는 그 규정의 개정안이 없습니다.", 4000); break; }
      busy("한/글 문서를 짓는 중…");
      try {
        const { buildDraftHwpx } = await import("./core/hwpxdraft.js?v=20261116a");
        const url = new URL("kit/양식/01.개정안/[양식] 규정 개정(안).hwpx",
                            document.baseURI).href;
        const got = await buildDraftHwpx(reg, url, {
          org: reg.org, kind: reg.kind, supp: ver?.supplement || reg.supplement,
          regId: tid === "work" ? "draft2025"
               : tid === "review" ? "draftSimsa"
               : tid === "uav" ? "draftUav" : "",
        });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(got.blob);
        a.download = `${reg.revLabel ? reg.revLabel + " " : ""}${got.name}`;
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 3000);
        toast(`${a.download} 을(를) 내려받습니다 — 조 ${got.조}개`
      + (got.표 || got.수식 || got.그림 ? ` ㆍ 표 ${got.표}개 ㆍ 수식 ${got.수식}개 ㆍ 그림 ${got.그림}개` : "")
          + (got.뺀개체 ? `${NL}표ㆍ수식 ${got.뺀개체}자리는 담지 않았습니다.`
                           + ` 온전한 문서는 [보고서] 로 받으십시오.` : ""),
          got.뺀개체 ? 8000 : 4000);
      } catch (e) {
        toast("한/글 문서를 짓지 못했습니다: " + e.message, 6000);
      } finally { busy(false); }
      break;
    }
    /* 한/글에서 고친 문서를 이 개정안으로 되받는다 —— 우클릭 차림의
       [한/글가져오기] 와 같은 길이되, 마디를 고르지 아니하고
       규정 한 벌을 통째로 잡는다. */
    case "revHwpxIn": {
      const tid = scopedTargetId();
      if (!tid) { toast("규정을 먼저 고르십시오.", 3000); break; }
      const reg = project.regNode(tid);
      if (!reg) { toast("이 판에는 그 규정의 개정안이 없습니다.", 4000); break; }
      await partFromHwpx(reg, reg);
      break;
    }

    case "delRev": {
      const tid = scopedTargetId();
      if (!tid) { toast("규정을 먼저 고르십시오.", 3000); break; }
      const vid = $("#editRevSelect")?.value || project.currentId;
      const cur = project.version(vid);
      if (!cur || cur.readonly) { toast("기준(현행)은 지울 수 없습니다.", 3500); break; }
      if (project.editableVersions.length <= 1) {
        toast("마지막 남은 판입니다 —— 지울 수 없습니다.", 4000); break;
      }
      /* 이 규정의 개정안이 다른 판에도 있는가 —— 없으면 지우지 아니한다 */
      const others = project.versions.filter((v) => !v.readonly && v.id !== vid)
        .filter((v) => (v.tree || []).some((n) => M.isRegNode(n) && n.targetId === tid));
      if (!others.length) {
        toast(`${targetById(tid)?.short || ""} 의 마지막 개정안입니다 —— 지우면 그 규정이 빕니다.`,
              5000);
        break;
      }
      const gone = (cur.tree || []).filter((n) => M.isRegNode(n))
        .map((n) => `${n.revLabel || cur.label}: ${n.revTitle || n.title || ""}`);
      const ok = await askYesNo(`개정안을 지웁니다`, [
        `판 ${cur.label} 을(를) 통째로 지웁니다.`,
        "이 판에 담긴 개정안이 모두 사라집니다 —— " + gone.join(" ㆍ "),
        "되돌릴 수 없습니다.",
      ], "지움");
      if (!ok) break;
      project.deleteVersion(vid);
      $("#editRevSelect").dataset.sig = "";
      paintEditHead();
      toast(`판 ${cur.label} 을(를) 지웠습니다.`, 3500);
      break;
    }
    case "renameRev": {
      const tid = scopedTargetId();
      const reg = tid ? project.regNode(tid) : null;
      if (!reg) { toast("규정을 먼저 고르십시오.", 3000); break; }
      const vid = $("#editRevSelect")?.value || project.currentId;
      const cur = project.version(vid);
      const r = cur ? (cur.tree || []).find((n) => M.isRegNode(n) && n.targetId === tid) : null;
      if (!r) break;
      const got = await askBox(
        `${targetById(tid)?.short || ""} 개정안 이름 바꾸기`, [
          { key: "label", label: "개정안 이름", value: r.revLabel || "",
            hint: "보기 — 작업-1.01" },
          { key: "title", label: "설명 (비워 두어도 됩니다)", value: r.revTitle || "" },
        ]);
      if (!got || !got.label) break;
      project.renameRev(tid, vid, got.label, got.title);
      $("#editRevSelect").dataset.sig = "";     // 목록을 다시 세운다
      paintEditHead();
      break;
    }

    /* 피인용조문 검색 — 이 규정이 부르는 남의 조문이 아직 성한지 본다.
       라이브러리에 색인된 규정의 조문 트리를 잣대로 삼는다. 색인이 없는
       규정은 '확인필요' 로 남긴다 — 모르는 것을 성하다고 하지 않는다. */
    case "cites": {
      const reg = project.regNode(scopedTargetId()) || project.regNodes[0];
      if (!reg) break;
      const cites = scanCitations(reg);
      if (!cites.length) { toast("이 규정에는 조 번호까지 적은 인용이 없습니다.", 3500); break; }
      busy(`인용 ${cites.length}건을 비교하는 중…`);
      const ids = neededDocs(cites, library.regulations);
      const docs = new Map();
      for (const id of ids) {
        try { docs.set(id, await loadReg(id)); } catch { /* 못 읽으면 확인필요로 남는다 */ }
      }
      busy(false);
      citecheck.open(gradeAll(cites, library.regulations, docs),
        { regName: reg.title, indexed: docs.size });
      break;
    }
    /* 규정 사이에서 갈린 말을 맞춘다 — 무엇을 왜 바꾸는지 먼저 보이고 묻는다.
       고친 조문마다 근거(현행 고시 명칭 + 국가공간정보 표준용어집 인용표준번호)를
       남기므로, 그것이 그대로 개정사유서와 신구대조표 비고란으로 간다. */
    case "terms": {
      const dry = project.unifyTerms({ dryRun: true });
      if (!dry.count) {
        toast("규정 사이에서 갈린 말이 없습니다 — 이미 다 맞춰져 있습니다.", 4000);
        break;
      }
      termsView.open(dry, TERM_RULES);
      break;
    }

    /* 자료 파일에서 다시 읽기 —— ㉭
       화면은 브라우저에 담아 둔 작업본을 파일보다 먼저 이어받는다. 그런데
       이 편집기의 자료는 scripts\ 의 연장들이 직접 고치므로, 그것을 화면에
       들이려면 갈아 끼워야 한다. [현행으로 초기화] 도 파일에서 읽기는 하나
       이름과 안내문이 「현행에서 다시 시작」 이라 개정안까지 날아가는 줄
       알게 되어 아무도 누르지 못하였다. 하는 일을 이름 그대로 적은 명령을
       따로 둔다. 갈아 끼우기 전에 지금 것을 갈무리하므로 잃는 것이 없다. */
    case "reload": {
      const names = staleTargets.length
        ? staleTargets.map((id) => targetById(id)?.short || id).join(" · ")
        : "";
      if (!await askYesNo("자료 파일에서 개정안을 다시 읽습니다", [
        "data 폴더의 draft*.json 을 읽어 화면을 갈아 끼웁니다.",
        ...(names ? [`파일이 더 새로운 규정 — ${names}`] : []),
        "지금 작업본은 갈아 끼우기 전에 따로 갈무리하므로 사라지지 않습니다.",
        "다만 화면에서만 고치고 파일에 옮기지 아니한 것은 보이지 않게 됩니다.",
      ], "다시 읽기")) break;

      let kept = null;
      try { kept = await AUTO.backup(project.toJSON()); } catch { /* 못 담아도 간다 */ }

      const entries = [];
      for (const t of allTargets()) {
        const regId = baseRegIdOf[t.id];
        if (!regId) continue;
        let draft = null;
        if (t.draft) { try { draft = await FS.loadJSON(t.draft); } catch { /* 없으면 현행에서 */ } }
        entries.push({ target: t, doc: await loadReg(regId), draft, regId });
      }
      if (!entries.length) { toast("자료를 하나도 읽지 못했습니다.", 4000); break; }

      project.loadFromTargets(entries);
      fileFp = {};
      for (const e of entries) fileFp[e.target.id] = SRC.fingerprint(e.draft);
      project.srcFp = { ...fileFp };
      staleTargets = [];
      const btn = $('[data-cmd="reload"]');
      if (btn) { btn.classList.remove("warn"); btn.title = ""; }

      _followingTarget = null;
      await followActiveTarget();
      const st = M.stats(project.tree);
      toast(`자료에서 다시 읽었습니다 — 개정 대상 ${project.regNodes.length}종 · 조문 ${st.조}개
`
            + (kept ? "이 브라우저에 있던 것은 갈무리해 두었습니다." : ""), 5200);
      break;
    }

    case "reset": {
      if (!await askYesNo("현행 규정에서 다시 시작합니다", [
        "지금까지 고친 내용이 모두 사라집니다.",
        "이 브라우저에 담아 둔 것도 함께 지웁니다.",
      ], "초기화")) break;
      await AUTO.clear();
      FS.resetTarget();
      const entries = [];
      for (const t of allTargets()) {
        const regId = baseRegIdOf[t.id];
        if (!regId) continue;
        let draft = null;
        if (t.draft) { try { draft = await FS.loadJSON(t.draft); } catch { /* 없으면 현행에서 */ } }
        entries.push({ target: t, doc: await loadReg(regId), draft, regId });
      }
      project.loadFromTargets(entries);
      _followingTarget = null;
      await followActiveTarget();
      toast("현행 규정으로 초기화했습니다.");
      break;
    }
  }
}

/* ============================================================
   검색 → 해당 조문으로 이동 + 조문 상세 표시
   ============================================================ */
let centerHits = [], centerAt = -1;

function runCenterSearch() {
  const q = $("#centerSearch").value;
  if (!q.trim()) {
    centerHits = []; centerAt = -1;
    editTree.setHighlight([]);
    $("#searchCount").textContent = "";
    return;
  }
  centerHits = M.search(project.tree, q);
  centerAt = -1;
  expandTo(project.tree, centerHits);
  setEditTree(project.selectedId);
  editTree.setHighlight(centerHits);
  $("#searchCount").textContent = centerHits.length ? `0/${centerHits.length}` : "없음";
  if (centerHits.length) stepCenterHit(1);
}

function stepCenterHit(dir) {
  if (!centerHits.length) return;
  centerAt = (centerAt + dir + centerHits.length) % centerHits.length;
  const id = centerHits[centerAt];
  expandAncestors(project.tree, id);
  project.select(id);                       // 상세 패널은 onProjectChange 가 갱신
  setEditTree(id);
  editTree.setHighlight(centerHits);
  $("#searchCount").textContent = `${centerAt + 1}/${centerHits.length}`;
  editTree.scrollToId?.(id);
}

function runRefSearch(pane) {
  const q = $(`#refSearch${pane.idx}`).value;
  const view = refTrees[pane.key];
  if (!q.trim()) {
    pane.hits = []; pane.hitAt = -1;
    view.setHighlight([]);
    $(`#refHit${pane.idx}`).textContent = "";
    return;
  }
  pane.hits = M.search(pane.tree, q);
  pane.hitAt = -1;
  expandTo(pane.tree, pane.hits);
  view.setData(pane.tree, pane.selectedId);
  view.setHighlight(pane.hits);
  $(`#refHit${pane.idx}`).textContent = pane.hits.length ? `0/${pane.hits.length}` : "없음";
  if (pane.hits.length) stepRefHit(pane, 1);
}

function stepRefHit(pane, dir) {
  if (!pane.hits.length) return;
  pane.hitAt = (pane.hitAt + dir + pane.hits.length) % pane.hits.length;
  const id = pane.hits[pane.hitAt];
  expandAncestors(pane.tree, id);
  pane.selectedId = id;
  const view = refTrees[pane.key];
  view.setData(pane.tree, id);
  view.setHighlight(pane.hits);
  $(`#refHit${pane.idx}`).textContent = `${pane.hitAt + 1}/${pane.hits.length}`;

  refreshRefDetail(pane);
  view.scrollToId?.(id);
}

/** 대상 노드의 조상들을 모두 펼친다 */
function expandAncestors(tree, id) {
  const path = M.pathOf(tree, id);
  for (let i = 0; i < path.length - 1; i++) path[i].collapsed = false;
}

/* ============================================================
   파일 열기 → 색인화 → (외국어면) 한글 대역 생성
   ============================================================ */
function pickRefFile() {
  return new Promise((resolve) => {
    const input = $("#refFilePicker");
    input.value = "";
    input.onchange = () => resolve(input.files && input.files[0] ? input.files[0] : null);
    input.click();
  });
}

function guessLang(lines) {
  const s = lines.slice(0, 500).join(" ");
  const ja = (s.match(/[぀-ヿ]/g) || []).length;          // 히라가나·가타카나
  const ko = (s.match(/[가-힣]/g) || []).length;
  const en = (s.match(/[A-Za-z]/g) || []).length;
  if (ko > ja && ko > en / 3) return "ko";
  if (ja > 20) return "ja";
  if (en > 200) return "en";
  return "ko";
}

async function importFileIntoPane(pane) {
  const file = await pickRefFile();
  if (!file) return;
  busy(`${file.name} 읽는 중…`);
  try {
    const { lines, kind, native } = await extractLines(file, (m) => busy(m));

    let doc;
    if (native) {
      doc = Object.assign({}, native, { id: `imp${++importedSeq}`, name: native.name || file.name });
    } else {
      busy("구조 분석 중…");
      const r = buildAuto(lines);
      const { tree, stats, mode } = r;
      if (!stats.조 && !stats.편 && !stats.장) {
        throw new Error("구조를 찾지 못했습니다.\n조문 형식(제N조 / 第N条) 또는 번호 매김 목차(1.2.3)가 있는 문서인지 확인해 주세요.");
      }
      const lang = guessLang(lines);
      doc = {
        id: `imp${++importedSeq}`,
        name: file.name.replace(/\.[^.]+$/, ""),
        org: "가져온 파일", kind: kind.toUpperCase(), no: "-", effective: "",
        lang, stats, tree, annex: [], source: "",
        indexMode: mode,
        imported: { fileName: file.name, kind, lines: lines.length, unmatched: r.unmatched || 0 },
      };

      if (lang === "ja" || lang === "en") {
        busy("한글 대역 생성 중…");
        const r = translateTree(tree, lang);
        doc.translated = { lang, coverage: r.coverage, dict: DICT_SIZE[lang] };
      }
    }

    // 프로젝트에 보관 → .pmproj 에 함께 저장된다
    project.addRefDoc(doc);
    syncRefLibrary();
    $(`#refSelect${pane.idx}`).value = doc.id;
    await setRefDoc(pane.key, doc.id);
    project.emit(`참조 규정 추가: ${doc.name}`);

    const t = doc.translated;
    toast(
      `${doc.name} — ${doc.indexMode === "목차" ? "목차 기준으로 " : ""}` +
      `${doc.stats.편 ? `1단 ${doc.stats.편} · ` : ""}2단 ${doc.stats.장} · 항목 ${doc.stats.조} 로 색인했습니다.` +
      (t ? `\n한글 대역 생성 완료 (용어 ${t.dict}개 적용, 치환률 약 ${Math.round(t.coverage * 100)}%). '표시' 에서 번역·대역으로 볼 수 있습니다.` : ""),
      t ? 8000 : 4500);
  } catch (err) {
    console.error(err);
    toast("파일을 열지 못했습니다.\n" + (err.message || err), 8000);
  } finally {
    busy(false);
  }
}

async function removeImported(pane) {
  const d = pane.doc && project.refDoc(pane.doc.id);
  if (!d) return;
  if (!await askYesNo(`「${d.name}」 을(를) 프로젝트에서 뺍니다`,
    ["불러온 참조 규정입니다 —— 목록에서 사라집니다."], "빼기")) return;
  project.removeRefDoc(d.id);
  library.regulations = library.regulations.filter((r) => r.id !== d.id);
  refCache.delete(d.id);
  syncRefLibrary();
  const first = library.regulations.find((r) => r.hasFullText && !r.imported);
  if (first) { $(`#refSelect${pane.idx}`).value = first.id; setRefDoc(pane.key, first.id); }
  toast(`제거했습니다 — ${d.name}`);
}

/* ============================================================
   참조 규정 드롭다운
     ① 창 — 핵심 규정(개정 대상)만
     ② 창 — 나머지를 다섯 묶음으로
          1 규정 내 별도규정 → 2 상위법령 → 3 하위규정
          → 4 국외 관련규정 → 5 기타 관련규정
   ------------------------------------------------------------
   '규정 내 별도규정' 은 공공측량 작업규정 조문이 「…」 로 인용하는 규정이다.
   scripts/gencites.py 가 library.json 의 citedIn 에 인용 조문을 적어 둔다.
   ============================================================ */
/* 묶음 차례는 손대는 규정마다 다르다 — 고정값이 아니라 그때그때 읽는다 */
const catOrder = () => (APP && APP.catOrder) || [];

/** KDS·KCS 계열은 상위 고시와 하위 기준을 한 묶음으로 본다 */
const isKdsKcs = (r) => r.category === "kds" || /(?:KDS|KCS)\s*12\s/.test(String(r.name || "") + " ");

/**
 * 규정 하나가 어느 묶음에 들어가는지
 * 성과심사·지하시설물은 폴더대로 따로 묶는다 — 인용 여부보다 먼저 본다.
 * (인용된 조문은 항목 옆에 그대로 표시되므로 정보가 사라지지 않는다)
 * 프로파일이 regroup 을 두면 그 결과를 한 번 더 손본다
 * (무인비행장치 편집기는 영상·점군 성과 규정을 앞 묶음으로 당긴다).
 */
function groupOf(r) {
  const g = baseGroupOf(r);
  // 무인비행장치 규정은 영상·점군 성과 규정을 앞 묶음으로 당긴다 (등록부의 aerial)
  if (APP && APP.aerialSet && APP.aerialSet.has(r.id)) return "aerial";
  return g;
}

function baseGroupOf(r) {
  if (r.category === "core") return "core";
  if (r.category === "review") return "review";
  if (r.category === "under") return "under";
  if (r.category === "safety") return "safety";
  // 연구보고서는 인용 여부보다 먼저 제 묶음으로 보낸다 — 규정이 아니라
  // 규정을 고칠 근거가 되는 문서다
  if (r.category === "research") return "research";
  if (isKdsKcs(r)) return "kds";
  if (r.citedIn && r.citedIn.length) return "cited";
  if (r.category === "law") return "law";
  if (r.category === "sub") return "sub";
  if (r.category === "intl") return "intl";
  return "etc";
}

/** 인용 조문 요약 — "제61조 외 4곳" */
function citedHint(r) {
  const c = r.citedIn || [];
  if (!c.length) return "";
  return c.length === 1 ? `  · ${c[0]}` : `  · ${c[0]} 외 ${c.length - 1}곳`;
}

function optionOf(r, cat) {
  // 조문이 없는 기준서(KDS·KCS·국외 사양서)는 편·장 수로 크기를 보인다
  const st = r.stats || {};
  const size = st.조 ? `  · ${st.조}조`
    : (st.편 || st.장) ? `  · 편 ${st.편 || 0} · 장 ${st.장 || 0}` : "";
  const tail = r.hasFullText ? `${size}${citedHint(r)}` : "  (파일만 보유 · 미색인)";
  return `<option value="${r.id}"${r.hasFullText ? "" : " disabled"}>${esc(r.name)}${tail}</option>`;
}

/**
 * @param {1|2} idx 어느 창의 목록인가
 */
/** 이 규정이 ① 창(개정 대상)에 드는가 — 손대는 대상이 정한다 */
function isCoreReg(r, group) {
  if (!APP) return false;
  return APP.coreGroup ? group === APP.coreGroup : r.name === APP.base;
}

function buildRefOptions(idx) {
  const pool = library.regulations.filter((r) => !r.imported && !r.shared);

  if (idx === 1) {
    /* ① 창에는 개정 대상 규정(3종)을 모두 띄운다.
       예전에는 이 편집기가 고치는 규정 하나만 있었다. 편집기를 합친 뒤로는
       규정(3종)을 오가므로, 여기서 규정을 고르면 ③ 창이 그 규정의 개정안으로
       따라간다 (③ 에서 고르면 ① 이 따라오는 것과 짝을 이룬다). */
    const byId = new Map(pool.map((r) => [r.id, r]));
    const opts = [];
    for (const t of allTargets()) {
      const r = byId.get(baseRegIdOf[t.id]);
      if (!r) continue;
      const on = t.id === (APP && APP.id) ? " selected" : "";
      opts.push(`<option value="${r.id}" data-target="${t.id}"${on}>`
        + `${esc(t.short)} — ${esc(r.name)}${r.stats?.조 ? `  · ${r.stats.조}조` : ""}</option>`);
    }
    if (!opts.length) {                       // 등록부를 아직 못 읽었을 때
      const core = pool.filter((r) => isCoreReg(r, groupOf(r)));
      return `<optgroup label="${APP.coreLabel} (${core.length})">`
        + core.map((r) => optionOf(r, "core")).join("") + `</optgroup>`;
    }
    return `<optgroup label="개정 대상 (${opts.length}종)">${opts.join("")}</optgroup>`;
  }

  const groups = new Map(catOrder().map(([k]) => [k, []]));
  for (const r of pool) {
    const g = groupOf(r);
    if (isCoreReg(r, g)) continue;                         // ② 창에는 넣지 않는다
    groups.get(g)?.push(r);
  }
  // 인용이 있는 묶음은 많이 인용된 것부터
  for (const k of ["cited", "review", "under"]) {
    groups.get(k)?.sort((a, b) =>
      ((b.citedIn || []).length - (a.citedIn || []).length)
      || a.name.localeCompare(b.name, "ko"));
  }

  let html = "";
  for (const [cat, label] of catOrder()) {
    const list = groups.get(cat);
    if (!list.length) continue;
    html += `<optgroup label="${label} (${list.length})">`
      + list.map((r) => optionOf(r, cat)).join("") + `</optgroup>`;
  }
  return html;
}

/* ---------- 개정안 창 — 상태로 골라 보기 ---------- */
/** 단추 이름 → 그 상태인가 (이동·수정 은 '수정' 에 든다) */
const FILTERS = {
  "수정": (n) => String(n.status || "").includes("수정"),
  // 자리만 옮긴 것 — 문언을 고친 것과 갈라서 본다. 둘 다인 것
  // (이동·수정)은 '수정' 에 들어 있으므로 여기서는 뺀다.
  "이동": (n) => String(n.status || "") === "이동",
  "신설": (n) => String(n.status || "").includes("신설"),
  // 용어를 바로잡은 것만 — 공청회에서 다툴 것과 다투지 아니할 것을 가른다.
  // gendraft2025.py 가 연구 검토의 '용어 오류·불일치' 지적이 걸린 조문에 표시해 둔다
  "용어": (n) => n.changeKind === "용어",
};
let editFilter = "";                 // "" 이면 전부 보인다

/** 걸리는 것을 조문과 별표·별지로 나누어 센다 */
function countStatus(fn) {
  let jo = 0, anx = 0;
  M.walk(project.tree, (x) => {
    if (x.level !== "조" || !fn(x)) return;
    if (x.annexRef || x.isAnnex) anx += 1; else jo += 1;
  });
  return { jo, anx, all: jo + anx };
}

function updateFilterCounts() {
  for (const b of document.querySelectorAll(".edit-foot .flt[data-flt]")) {
    const key = b.dataset.flt;
    if (!key) continue;
    b.querySelector(".n").textContent = ` ${countStatus(FILTERS[key]).jo}`;
  }
}

function applyEditFilter(key) {
  editFilter = FILTERS[key] ? key : "";
  editTree.setFilter(editFilter ? FILTERS[editFilter] : null);
  for (const b of document.querySelectorAll(".edit-foot .flt")) {
    b.classList.toggle("on", (b.dataset.flt || "") === editFilter);
    b.classList.toggle("off", (b.dataset.flt || "") !== editFilter);
  }
  if (!editFilter) {
    $("#editHint").textContent = "노드를 끌어 위치를 바꾸면 조 번호가 자동으로 다시 매겨집니다.";
    return;
  }
  const c = countStatus(FILTERS[editFilter]);
  const lbl = editFilter === "용어" ? "용어를 바로잡은" : `${editFilter}`;
  $("#editHint").textContent =
    `${lbl} 조문 ${c.jo}개${c.anx ? ` · 별표·별지 ${c.anx}건` : ""} 만 보입니다. [전체] 로 되돌립니다.`;
}

/** 프로젝트에 보관된 참조 규정을 두 창의 드롭다운·캐시에 반영 */
function syncRefLibrary() {
  for (const d of project.refDocs) {
    refCache.set(d.id, d);
    if (!library.regulations.some((r) => r.id === d.id)) {
      library.regulations.push({
        id: d.id, name: d.name, org: d.org, kind: d.kind, no: d.no,
        effective: d.effective, lang: d.lang, category: "imported",
        source: "", stats: d.stats, file: null, hasFullText: true, imported: true,
      });
    }
  }
  for (const p of refPanes) {
    const sel = $(`#refSelect${p.idx}`);
    const keep = sel.value;
    let g = sel.querySelector('optgroup[data-imported]');
    if (project.refDocs.length === 0) { g?.remove(); continue; }
    if (!g) {
      g = document.createElement("optgroup");
      g.dataset.imported = "1";
      sel.insertBefore(g, sel.firstChild);
    }
    g.label = `가져온 파일 (${project.refDocs.length})`;
    g.innerHTML = project.refDocs.map((d) =>
      `<option value="${d.id}">${esc(d.name)}${d.stats?.조 ? `  · ${d.stats.조}조` : ""}${d.translated ? "  (한글 대역)" : ""}</option>`).join("");
    if ([...sel.options].some((o) => o.value === keep)) sel.value = keep;
  }
  updateRemoveButtons();
  for (const i of [1, 2]) pickers[i]?.refresh();
}

function updateRemoveButtons() {
  for (const p of refPanes) {
    const imported = !!(p.doc && project.refDoc(p.doc.id));
    $(`#refDel${p.idx}`).classList.toggle("hidden", !imported);
    $(`#refShare${p.idx}`).classList.toggle("hidden", !(imported && GH.hasToken() && GH.getConfig().owner));
  }
}

/** 불러온 참조 규정을 공유 저장소에 올린다 */
async function shareImported(pane) {
  const d = pane.doc && project.refDoc(pane.doc.id);
  if (!d) return;
  if (!GH.hasToken() || !GH.getConfig().owner) {
    toast("먼저 [공유 저장소] 에서 저장소를 연결하세요.", 4500);
    return;
  }
  if (!await askYesNo(`「${d.name}」 을(를) 공유 저장소에 올립니다`,
    ["같은 이름이 있으면 갱신됩니다."], "올리기")) return;
  busy("공유 저장소에 올리는 중…");
  try {
    const r = await GH.writeRef(d);
    d.shared = { path: r.path, at: new Date().toISOString() };
    await loadSharedRefs();
    toast(`공유했습니다 — ${r.name}
다른 사람은 참조 규정 목록의 [공유 규정] 에서 바로 열 수 있습니다.`, 6000);
  } catch (e) {
    toast("공유 실패: " + e.message, 6000);
  } finally { busy(false); }
}

/** 저장소에 올라와 있는 참조 규정을 목록에 반영 */
let sharedRefs = [];
async function loadSharedRefs() {
  // 읽기는 토큰이 없어도 된다 —— 공개 저장소이기 때문이다
  if (!GH.getConfig().owner) return;
  try { sharedRefs = await GH.listRefs(); } catch { sharedRefs = []; }
  for (const p of refPanes) {
    const sel = $(`#refSelect${p.idx}`);
    const keep = sel.value;
    let g = sel.querySelector("optgroup[data-shared]");
    if (!sharedRefs.length) { g?.remove(); continue; }
    if (!g) {
      g = document.createElement("optgroup");
      g.dataset.shared = "1";
      sel.insertBefore(g, sel.firstChild);
    }
    g.label = `공유 규정 (${sharedRefs.length})`;
    g.innerHTML = sharedRefs.map((r) =>
      `<option value="shared:${esc(r.path)}">${esc(r.name)}</option>`).join("");
    if ([...sel.options].some((o) => o.value === keep)) sel.value = keep;
  }
  for (const i of [1, 2]) pickers[i]?.refresh();
}

/** 저장된 참조 창 상태(문서·표시모드) 복원 */
async function restorePaneStates() {
  for (const pane of refPanes) {
    const st = project.ui[pane.key];
    if (!st || !st.docId) continue;
    const sel = $(`#refSelect${pane.idx}`);
    if (![...sel.options].some((o) => o.value === st.docId)) continue;
    sel.value = st.docId;
    pane.mode = st.mode || "orig";
    await setRefDoc(pane.key, st.docId);
  }
}

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ---------- 보조 ---------- */
function busy(msg) {
  const el = $("#busy");
  if (msg === false) { el.classList.add("hidden"); return; }
  $("#busyMsg").textContent = msg;
  el.classList.remove("hidden");
}

function expandTo(tree, ids) {
  const set = new Set(ids);
  (function rec(list) {
    let any = false;
    for (const n of list) {
      const inner = rec(n.children);
      const self = set.has(n.id);
      if (inner) n.collapsed = false;
      if (inner || self) any = true;
    }
    return any;
  })(tree);
}

function setRef2Visible(show) {
  $("#refBlock2").classList.toggle("hidden", !show);
  $("#refSplit").classList.toggle("hidden", !show);
  $("#btnAddRef2").classList.toggle("hidden", show);
  if (show) refTrees.ref2?.render();
}

/** 참조 창 사이 가로 분할선 */
function setupRefSplitter() {
  const sp = $("#refSplit");
  sp.addEventListener("mousedown", (e) => {
    e.preventDefault();
    sp.classList.add("dragging");
    const b2 = $("#refBlock2");
    const startY = e.clientY;
    const startH = b2.getBoundingClientRect().height;
    const total = $(".pane-ref").getBoundingClientRect().height;
    const onMove = (ev) => {
      const h = Math.max(90, Math.min(total - 150, startH - (ev.clientY - startY)));
      b2.style.height = h + "px";
    };
    const onUp = () => {
      sp.classList.remove("dragging");
      document.removeEventListener("mousemove", onMove);
      document.removeEventListener("mouseup", onUp);
    };
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
  });
}

function setupSplitters() {
  document.querySelectorAll(".splitter").forEach((sp) => {
    sp.addEventListener("mousedown", (e) => {
      e.preventDefault();
      sp.classList.add("dragging");
      // 늘어나는 칸(조문 상세) 말고 고정 칸의 폭을 바꾼다
      const left = sp.previousElementSibling;
      const right = sp.nextElementSibling;
      const growL = parseFloat(getComputedStyle(left).flexGrow) || 0;
      const target = growL > 0 ? right : left;
      const sign = target === left ? 1 : -1;
      const startX = e.clientX;
      const startW = target.getBoundingClientRect().width;
      const onMove = (ev) => {
        const w = Math.max(200, Math.min(900, startW + sign * (ev.clientX - startX)));
        target.style.width = w + "px";
        target.style.flex = "none";
        target.style.maxWidth = "none";
      };
      const onUp = () => {
        sp.classList.remove("dragging");
        document.removeEventListener("mousemove", onMove);
        document.removeEventListener("mouseup", onUp);
      };
      document.addEventListener("mousemove", onMove);
      document.addEventListener("mouseup", onUp);
    });
  });
}

/**
 * 규정 창의 머리글 — 매뉴얼·기준서처럼 고시번호나 시행일이 없는 문서도 있다.
 * 없는 것은 '제-호' 로 채우지 아니하고 뺀다.
 */
function metaLine(d) {
  const no = d.no && d.no !== "-" ? String(d.no) : "";
  const dt = fmtDate(d.effective);
  /* 원문 파일이 함께 담긴 문서는 머리글에서 바로 열 수 있게 한다.
     서고 101종에 한/글과 PDF 를 들였으므로(scripts/putdocs.py), 딱지는
     꼴에 따라 「원문 한/글」ㆍ「원문 PDF」 로 적고 둘 다 있으면 둘 다 건다. */
  const kindOf = (u) => (/\.hwpx?$/i.test(u) ? "한/글"
    : /\.pdf$/i.test(u) ? "PDF"
    : /\.docx?$/i.test(u) ? "워드" : "파일");
  const links = (d.docFiles && d.docFiles.length ? d.docFiles
    : d.docFile ? [d.docFile] : [])
    .map((u) => ` · <a class="btnlink" href="${encodeURI(u)}" target="_blank"
         rel="noopener" title="원문을 새 창에서 엽니다">원문 ${kindOf(u)}</a>`)
    .join("");
  const file = links;
  return `${d.org} ${d.kind}`
    + (no ? ` 제${no}호` : "")
    + (dt ? ` · ${no ? "시행 " : ""}${dt}` : "")
    + file;
}

let toastTimer;
function toast(msg, ms = 2200) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.add("hidden"), ms);
}
