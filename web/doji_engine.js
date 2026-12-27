/* 同時手番将棋（H3ルール）判定エンジン JavaScript版
   Copyright (c) 2026 堀内清光  MIT License
   Python版 doji_engine.py と同じ判定をする。座標は [筋, 段]。
   resolveTurn の events には、画面の動きに使う情報（駒の id と位置）も入れてある。 */
const Doji = (() => {
  const HAND = ["歩", "香", "桂", "銀", "金", "角", "飛", "王"];
  const DROPPABLE = HAND.slice(0, 7);
  const PROMOTE = { 歩: "と", 香: "杏", 桂: "圭", 銀: "全", 角: "馬", 飛: "龍" };
  const UNPROMOTE = Object.fromEntries(Object.entries(PROMOTE).map(([a, b]) => [b, a]));
  const RANK = { 歩: 10, 香: 20, 桂: 30, 銀: 40, と: 42, 杏: 44, 圭: 46, 全: 48, 金: 50, 角: 60, 飛: 70, 馬: 80, 龍: 90, 王: 100 };
  const MAX_ACTIONS = 3;
  const NAME = { S: "南軍", N: "北軍" };
  class StrategyError extends Error {}

  let seq = 0;
  const newId = () => "p" + Date.now().toString(36) + (seq++).toString(36);
  const opp = s => (s === "S" ? "N" : "S");
  const base = k => UNPROMOTE[k] || k;
  const fwd = s => (s === "S" ? -1 : 1);
  const same = (a, b) => a[0] === b[0] && a[1] === b[1];
  const inBoard = p => p[0] >= 1 && p[0] <= 9 && p[1] >= 1 && p[1] <= 9;
  const get = (b, p) => b[p[1] - 1][9 - p[0]];
  const set = (b, p, v) => { b[p[1] - 1][9 - p[0]] = v; };
  const posText = p => p[0] + "一二三四五六七八九"[p[1] - 1];
  const emptyBoard = () => Array.from({ length: 9 }, () => Array(9).fill(null));
  const emptyHands = () => ({ S: Object.fromEntries(HAND.map(k => [k, 0])), N: Object.fromEntries(HAND.map(k => [k, 0])) });
  const copyBoard = b => b.map(r => r.map(p => p && { ...p }));
  const copyHands = h => ({ S: { ...h.S }, N: { ...h.N } });
  const piece = (kind, owner, id) => ({ id: id || newId(), owner, kind });
  const count = (b, h) => b.flat().filter(Boolean).length + ["S", "N"].reduce((t, s) => t + HAND.reduce((u, k) => u + h[s][k], 0), 0);

  function between(a, b) {
    const df = b[0] - a[0], dr = b[1] - a[1];
    if (!(df === 0 || dr === 0 || Math.abs(df) === Math.abs(dr))) return [];
    const out = [], n = Math.max(Math.abs(df), Math.abs(dr));
    for (let i = 1; i < n; i++) out.push([a[0] + Math.sign(df) * i, a[1] + Math.sign(dr) * i]);
    return out;
  }

  function initial(variant) {
    const b = emptyBoard(), h = emptyHands();
    [..."香桂銀金王金銀桂香"].forEach((k, i) => { set(b, [9 - i, 1], piece(k, "N")); set(b, [9 - i, 9], piece(k, "S")); });
    set(b, [8, 2], piece("飛", "N")); set(b, [2, 2], piece("角", "N"));
    set(b, [8, 8], piece("角", "S")); set(b, [2, 8], piece("飛", "S"));
    if (variant === "B") { h.S.歩 = 9; h.N.歩 = 9; }
    else for (let f = 1; f <= 9; f++) { set(b, [f, 3], piece("歩", "N")); set(b, [f, 7], piece("歩", "S")); }
    return { board: b, hands: h };
  }

  function shapeOk(kind, side, df, dr) {
    if (!df && !dr) return false;
    const f = fwd(side), a = Math.abs(df), b = Math.abs(dr);
    switch (kind) {
      case "歩": return df === 0 && dr === f;
      case "香": return df === 0 && dr * f > 0;
      case "桂": return a === 1 && dr === 2 * f;
      case "銀": return a <= 1 && b === 1 && (dr === f || a === 1);
      case "王": return Math.max(a, b) === 1;
      case "飛": return !df || !dr;
      case "角": return a === b;
      case "龍": return !df || !dr || (a === 1 && b === 1);
      case "馬": return a === b || a + b === 1;
      default: return (a <= 1 && dr === f) || (a === 1 && dr === 0) || (df === 0 && dr === -f);
    }
  }
  const inZone = (s, r) => (s === "S" ? r <= 3 : r >= 7);
  const canPromote = (k, s, a, b) => !!PROMOTE[k] && (inZone(s, a[1]) || inZone(s, b[1]));
  function mustPromote(k, s, p) {
    const left = s === "S" ? p[1] - 1 : 9 - p[1];
    return ((k === "歩" || k === "香") && left === 0) || (k === "桂" && left <= 1);
  }

  /* 自軍の情報だけで作戦を調べる。moves は処理順に並べて返す。 */
  function validate(board, hands, strategy, side) {
    const drops = (strategy.drops || []).map(d => ({ ...d }));
    let moves = (strategy.moves || []).map(m => ({ ...m, promote: !!m.promote }));
    const bad = t => { throw new StrategyError(t); };
    if (drops.length + moves.length > MAX_ACTIONS) bad(`打つ・動かすは合わせて${MAX_ACTIONS}手までです`);
    const vb = copyBoard(board), vh = { ...hands[side] };
    for (const { kind, pos } of drops) {
      if (!DROPPABLE.includes(kind)) bad(`${kind}は打てません`);
      if (!inBoard(pos)) bad("盤の外には打てません");
      if (!(vh[kind] > 0)) bad(`持ち駒に${kind}がありません`);
      if (get(vb, pos)) bad(`${posText(pos)}には駒があり、打てません`);
      if (mustPromote(kind, side, pos)) bad(`${kind}は${posText(pos)}に打てません（行き所のない段）`);
      if (kind === "歩") for (let r = 1; r <= 9; r++) {
        const p = get(vb, [pos[0], r]);
        if (p && p.owner === side && p.kind === "歩") bad(`二歩です（${pos[0]}筋に自軍の歩があります）`);
      }
      vh[kind]--;
      set(vb, pos, { ...piece(kind, side, "v"), dropped: true });
    }
    for (const m of moves) {
      if (!inBoard(m.start) || !inBoard(m.end)) bad("盤の外の座標です");
      const p = get(board, m.start);
      if (!p || p.owner !== side) bad(`${posText(m.start)}に自軍の駒がありません`);
      if (p.kind !== m.kind) bad(`${posText(m.start)}の駒は${p.kind}です`);
    }
    moves = moves.map((m, i) => [m, i]).sort((x, y) => RANK[y[0].kind] - RANK[x[0].kind] || x[1] - y[1]).map(x => x[0]);
    for (const { kind, start, end, promote } of moves) {
      const p = get(vb, start);
      if (!p || p.owner !== side) bad(`${posText(start)}に動かせる駒がありません`);
      if (p.moved || p.dropped) bad("同じターンに動かした駒・打った駒は動かせません");
      if (!shapeOk(kind, side, end[0] - start[0], end[1] - start[1])) bad(`${kind}は${posText(end)}へは動けません`);
      if (kind !== "桂") for (const q of between(start, end)) if (get(vb, q)) bad(`${posText(q)}に駒があり、通過できません`);
      const d = get(vb, end);
      if (d && d.owner === side) bad(`${posText(end)}には自軍の駒があり、着けません`);
      if (promote) { if (!canPromote(kind, side, start, end)) bad(`${kind}はここでは成れません`); }
      else if (mustPromote(kind, side, end)) bad(`${kind}は${posText(end)}では必ず成ります`);
      set(vb, start, null);
      set(vb, end, { ...p, moved: true });
    }
    return { drops, moves };
  }

  /* 1ターンの判定：drop戦 → 交差戦 → 迎撃戦 → 到着地戦 → 勝敗 */
  function resolveTurn(board, hands, stS, stN) {
    const v = { S: validate(board, hands, stS, "S"), N: validate(board, hands, stN, "N") };
    const total = count(board, hands), events = [], b = copyBoard(board), h = copyHands(hands);
    const take = (s, k) => { h[s][base(k)]++; };
    let movers = [];
    for (const s of ["S", "N"]) for (const m of v[s].moves) {
      const p = get(b, m.start);
      movers.push({ id: p.id, side: s, kind: m.kind, start: m.start, end: m.end, promote: m.promote });
      set(b, m.start, null);
    }
    // 1. drop戦
    for (const s of ["S", "N"]) for (const d of v[s].drops) {
      const other = v[opp(s)].drops.find(e => same(e.pos, d.pos));
      h[s][d.kind]--;
      if (other) {
        h[opp(s)][d.kind]++;
        if (s === "S") events.push({ phase: "drop", type: "clash", pos: d.pos, S: d.kind, N: other.kind,
          text: `${posText(d.pos)}に両軍が打つ。南軍の${d.kind}と北軍の${other.kind}を交換して持ち駒に` });
      } else {
        const p = { ...piece(d.kind, s), dropped: true };
        set(b, d.pos, p);
        events.push({ phase: "drop", type: "place", pos: d.pos, side: s, kind: d.kind, id: p.id, text: `${NAME[s]}が${posText(d.pos)}に${d.kind}を打つ` });
      }
    }
    // 2. 交差戦
    const crossed = new Set();
    movers.forEach((a, i) => movers.slice(i + 1).forEach(c => {
      if (a.side !== c.side && same(a.start, c.end) && same(a.end, c.start)) {
        take(c.side, a.kind); take(a.side, c.kind); crossed.add(a.id).add(c.id);
        events.push({ phase: "cross", a, b: c, text: `${posText(a.start)}と${posText(a.end)}で入れ替わり。${NAME[a.side]}の${a.kind}と${NAME[c.side]}の${c.kind}を交換して持ち駒に` });
      }
    }));
    movers = movers.filter(m => !crossed.has(m.id));
    // 3. 迎撃戦（到着地は対象外）
    movers = movers.filter(m => {
      const at = between(m.start, m.end).find(q => { const t = get(b, q); return t && t.dropped && t.owner !== m.side; });
      if (!at) return true;
      take(opp(m.side), m.kind);
      events.push({ phase: "intercept", m, at, text: `${NAME[m.side]}の${m.kind}（${posText(m.start)}→${posText(m.end)}）が${posText(at)}の打ち駒に取られる` });
      return false;
    });
    // 4. 到着地戦
    const done = new Set();
    for (const m of movers) {
      if (done.has(m.id)) continue;
      const c = movers.find(x => x.id !== m.id && same(x.end, m.end)), t = get(b, m.end);
      if (c) {
        if (c.side === m.side || t) throw new Error("到着地戦の状況が不正です");
        done.add(c.id); take(c.side, m.kind); take(m.side, c.kind);
        events.push({ phase: "arrival", type: "clash", a: m, b: c, text: `${posText(m.end)}に両軍が到着。${NAME[m.side]}の${m.kind}と${NAME[c.side]}の${c.kind}を交換して持ち駒に` });
        continue;
      }
      if (t && t.owner === m.side) throw new Error("到着地に自軍の駒があります");
      const kind = m.promote ? PROMOTE[m.kind] : m.kind;
      if (t) take(m.side, t.kind);
      set(b, m.end, piece(kind, m.side, m.id));
      events.push({ phase: "arrival", type: t ? "take" : "land", m, kind, victim: t && { id: t.id, kind: t.kind, owner: t.owner },
        text: `${NAME[m.side]}の${m.kind}が${posText(m.end)}` + (t ? `で${NAME[t.owner]}の${t.kind}を取る` : "に着く") + (m.promote ? "（成）" : "") });
    }
    b.flat().forEach(p => { if (p) delete p.dropped; });
    if (count(b, h) !== total) throw new Error("駒の総数が変わりました");
    const s = h.S.王 > 0, n = h.N.王 > 0;
    return { board: b, hands: h, events, plans: v, result: s && n ? "draw" : s ? "S_win" : n ? "N_win" : "continue" };
  }

  return { HAND, DROPPABLE, PROMOTE, RANK, MAX_ACTIONS, NAME, StrategyError, opp, base, same, get, set, posText, emptyBoard, emptyHands,
    copyBoard, copyHands, piece, between, initial, shapeOk, canPromote, mustPromote, validate, resolveTurn };
})();
if (typeof module !== "undefined") module.exports = Doji;
