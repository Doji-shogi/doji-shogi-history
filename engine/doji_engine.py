"""
同時手番将棋（H3ルール）判定エンジン

Copyright (c) 2026 堀内清光
MIT License（リポジトリ直下の LICENSE を参照）

方針
- print / input を使わない。入力は辞書とリスト、出力も辞書とリストだけ。
  そのため、コンソール版・サーバー・ブラウザ画面のどこからでも同じ判定を呼べる。
- 座標は (筋, 段)。南(S)は段番号が小さい方へ、北(N)は大きい方へ進む。
- 駒は辞書 {"id","owner","kind","promoted","pos","state"}。成駒は kind が「と・杏・圭・全・馬・龍」。
- 持ち駒は {"S": {"歩": n, ...}, "N": {...}}（未成駒のみ。王も数える）。

主な入口
- build_initial_board(variant) / build_initial_hands(variant)   初期配置（"A" 通常、"B" 歩を持ち駒化）
- validate_strategy(board, hands, strategy, side)              作戦の合法性チェック（不正なら StrategyError）
- resolve_turn(board, hands, strategy_S, strategy_N)           1ターンの判定（drop戦→交差戦→迎撃戦→到着地戦→勝敗）

作戦(strategy)の形:
  {"drops": [{"kind": "歩", "pos": (5, 5)}],
   "moves": [{"kind": "角", "start": (8, 8), "end": (2, 2), "promote": False}]}
  pos は (筋, 段) のタプルでもリストでもよい（JSON から来ても動く）。
"""
import copy
import uuid

HAND_KINDS = ["歩", "香", "桂", "銀", "金", "角", "飛", "王"]
DROPPABLE = ["歩", "香", "桂", "銀", "金", "角", "飛"]
PROMOTE_MAP = {"歩": "と", "香": "杏", "桂": "圭", "銀": "全", "角": "馬", "飛": "龍"}
UNPROMOTE_MAP = {v: k for k, v in PROMOTE_MAP.items()}
GOLD_LIKE = {"金", "と", "杏", "圭", "全"}

# 駒の処理優先順位（仕様書3.3）：王 > 龍 > 馬 > 飛 > 角 > 金 > 全 > 圭 > 杏 > と > 銀 > 桂 > 香 > 歩
INITIATIVE = {
    "歩": 10, "香": 20, "桂": 30, "銀": 40, "と": 42, "杏": 44, "圭": 46, "全": 48,
    "金": 50, "角": 60, "飛": 70, "馬": 80, "龍": 90, "王": 100,
}

MAX_ACTIONS = 3  # 1ターンに「打つ」と「動かす」を合わせて3手まで
SIDE_NAME = {"S": "南軍", "N": "北軍"}


class StrategyError(ValueError):
    """作戦（入力）が規則に合わない。"""


class EngineError(RuntimeError):
    """エンジン内部の矛盾（本来は起きない）。"""


# ============================================================
# 基本ヘルパー
# ============================================================
def opposite(side):
    return "N" if side == "S" else "S"


def base_kind(kind):
    """成駒 → 未成駒（持ち駒に戻すとき）。"""
    return UNPROMOTE_MAP.get(kind, kind)


def forward(side):
    return -1 if side == "S" else 1


def in_board(pos):
    try:
        f, r = pos
    except (TypeError, ValueError):
        return False
    return isinstance(f, int) and isinstance(r, int) and 1 <= f <= 9 and 1 <= r <= 9


def pos_text(pos):
    return f"{pos[0]}{pos[1]}"


def _idx(pos):
    return pos[1] - 1, 9 - pos[0]


def get_piece(board, pos):
    r, c = _idx(pos)
    return board[r][c]


def set_piece(board, pos, piece):
    r, c = _idx(pos)
    board[r][c] = piece


def empty_board():
    return [[None for _ in range(9)] for _ in range(9)]


def empty_hands():
    return {"S": {k: 0 for k in HAND_KINDS}, "N": {k: 0 for k in HAND_KINDS}}


def copy_board(board):
    return [[None if p is None else dict(p) for p in row] for row in board]


def make_piece(kind, owner, pos, state="静止", pid=None):
    return {
        "id": pid or uuid.uuid4().hex,
        "owner": owner,
        "kind": kind,
        "promoted": kind in UNPROMOTE_MAP,
        "pos": tuple(pos),
        "state": state,
    }


def count_pieces(board, hands):
    on_board = sum(1 for row in board for p in row if p is not None)
    in_hands = sum(sum(hands[s].values()) for s in ("S", "N"))
    return on_board + in_hands


def squares_between(start, end):
    """start と end の間（両端を除く）の、直線・斜め上のマス。直線でなければ空。"""
    df, dr = end[0] - start[0], end[1] - start[1]
    if df == 0 and dr == 0:
        return []
    if not (df == 0 or dr == 0 or abs(df) == abs(dr)):
        return []
    sf = (df > 0) - (df < 0)
    sr = (dr > 0) - (dr < 0)
    f, r = start[0] + sf, start[1] + sr
    path = []
    while (f, r) != tuple(end):
        path.append((f, r))
        f += sf
        r += sr
    return path


# ============================================================
# 初期配置
# ============================================================
def build_initial_board(variant="A"):
    """
    A版: 通常の将棋と同じ配置。
    B版: 歩を盤から除く（build_initial_hands("B") で持ち駒に入る）。
    北(N)が1〜3段目、南(S)が7〜9段目。
    """
    board = empty_board()

    def place(kind, owner, f, r):
        set_piece(board, (f, r), make_piece(kind, owner, (f, r)))

    back = ["香", "桂", "銀", "金", "王", "金", "銀", "桂", "香"]
    for i, kind in enumerate(back):
        f = 9 - i
        place(kind, "N", f, 1)
        place(kind, "S", f, 9)

    # 通常の将棋: 北は 8二=飛・2二=角、南は 8八=角・2八=飛
    place("飛", "N", 8, 2)
    place("角", "N", 2, 2)
    place("角", "S", 8, 8)
    place("飛", "S", 2, 8)

    if variant == "A":
        for f in range(1, 10):
            place("歩", "N", f, 3)
            place("歩", "S", f, 7)
    elif variant != "B":
        raise ValueError("variant は 'A' か 'B'")
    return board


def build_initial_hands(variant="A"):
    hands = empty_hands()
    if variant == "B":
        hands["S"]["歩"] = 9
        hands["N"]["歩"] = 9
    return hands


# ============================================================
# 駒の動き・成り
# ============================================================
def move_shape_ok(kind, side, df, dr):
    """駒の動き方（将棋と同じ）。経路上の駒は見ない。"""
    if df == 0 and dr == 0:
        return False
    fwd = forward(side)
    a, b = abs(df), abs(dr)
    if kind == "歩":
        return df == 0 and dr == fwd
    if kind == "香":
        return df == 0 and dr * fwd > 0
    if kind == "桂":
        return a == 1 and dr == 2 * fwd
    if kind == "銀":
        return (df, dr) in [(0, fwd), (-1, fwd), (1, fwd), (-1, -fwd), (1, -fwd)]
    if kind in GOLD_LIKE:
        return (df, dr) in [(0, fwd), (-1, fwd), (1, fwd), (-1, 0), (1, 0), (0, -fwd)]
    if kind == "王":
        return max(a, b) == 1
    if kind == "飛":
        return df == 0 or dr == 0
    if kind == "角":
        return a == b
    if kind == "龍":
        return df == 0 or dr == 0 or (a == 1 and b == 1)
    if kind == "馬":
        return a == b or a + b == 1
    return False


def _in_zone(side, rank):
    return rank <= 3 if side == "S" else rank >= 7


def can_promote(kind, side, start, end):
    if kind not in PROMOTE_MAP:
        return False
    return _in_zone(side, start[1]) or _in_zone(side, end[1])


def must_promote(kind, side, end):
    rank = end[1]
    if side == "S":
        return (kind in ("歩", "香") and rank == 1) or (kind == "桂" and rank <= 2)
    return (kind in ("歩", "香") and rank == 9) or (kind == "桂" and rank >= 8)


# ============================================================
# 作戦の検査
# ============================================================
def normalize_strategy(strategy, side):
    try:
        strategy = strategy or {}
        drops = [
            {"kind": d["kind"], "pos": tuple(d["pos"]), "side": side}
            for d in strategy.get("drops", [])
        ]
        moves = [
            {
                "kind": m["kind"],
                "start": tuple(m["start"]),
                "end": tuple(m["end"]),
                "promote": bool(m.get("promote", False)),
                "side": side,
            }
            for m in strategy.get("moves", [])
        ]
    except (KeyError, TypeError, AttributeError) as e:
        raise StrategyError(f"作戦データの形式が不正です: {e!r}")
    return {"drops": drops, "moves": moves}


def validate_strategy(board, hands, strategy, side):
    """
    自軍の情報だけで作戦の合法性を調べる。
    戻り値: 正規化した作戦。moves は「処理順」（優先順位の高い駒から。同順位は入力順）に並べ替え済み。
    不正なら StrategyError。
    """
    s = normalize_strategy(strategy, side)
    name = SIDE_NAME[side]

    if len(s["drops"]) + len(s["moves"]) > MAX_ACTIONS:
        raise StrategyError(f"{name}: 打つ・動かすは合わせて{MAX_ACTIONS}手までです")

    vb = copy_board(board)           # 自軍視点の仮想盤
    vh = dict(hands[side])           # 自軍の仮想持ち駒

    # --- 打ち駒（先に処理される） ---
    for d in s["drops"]:
        kind, pos = d["kind"], d["pos"]
        if kind not in DROPPABLE:
            raise StrategyError(f"{name}: {kind}は打てません")
        if not in_board(pos):
            raise StrategyError(f"{name}: 盤外には打てません")
        if vh.get(kind, 0) <= 0:
            raise StrategyError(f"{name}: 持ち駒に{kind}がありません")
        if get_piece(vb, pos) is not None:
            raise StrategyError(f"{name}: {pos_text(pos)}には駒があり打てません")
        if must_promote(kind, side, pos):  # 行き場のない段（歩・香は最終段、桂は最終2段）
            raise StrategyError(f"{name}: {kind}は{pos_text(pos)}に打てません（行き場のない段）")
        if kind == "歩":
            for r in range(1, 10):
                p = get_piece(vb, (pos[0], r))
                if p is not None and p["owner"] == side and p["kind"] == "歩":
                    raise StrategyError(f"{name}: 二歩です（{pos[0]}筋に自軍の歩があります）")
        vh[kind] -= 1
        set_piece(vb, pos, make_piece(kind, side, pos, state="打"))

    # --- 移動駒を処理順に並べる ---
    keyed = []
    for i, m in enumerate(s["moves"]):
        if not in_board(m["start"]) or not in_board(m["end"]):
            raise StrategyError(f"{name}: 盤外の座標です")
        p = get_piece(board, m["start"])
        if p is None or p["owner"] != side:
            raise StrategyError(f"{name}: {pos_text(m['start'])}に自軍の駒がありません")
        if m["kind"] != p["kind"]:
            raise StrategyError(
                f"{name}: {pos_text(m['start'])}の駒は{p['kind']}です（{m['kind']}ではありません）"
            )
        keyed.append((-INITIATIVE[p["kind"]], i, m))
    keyed.sort(key=lambda t: (t[0], t[1]))

    # --- 順番に仮想盤へ適用しながら検査 ---
    for _, _, m in keyed:
        start, end, kind = m["start"], m["end"], m["kind"]
        p = get_piece(vb, start)
        if p is None or p["owner"] != side:
            raise StrategyError(f"{name}: {pos_text(start)}に動かせる駒がありません（同じ駒の二度動かし等）")
        if p.get("moved") or p.get("state") == "打":
            raise StrategyError(f"{name}: 同じターンに動かした駒・打った駒は動かせません")

        df, dr = end[0] - start[0], end[1] - start[1]
        if not move_shape_ok(kind, side, df, dr):
            raise StrategyError(f"{name}: {kind}は{pos_text(start)}から{pos_text(end)}へは動けません")

        if kind != "桂":
            for sq in squares_between(start, end):
                if get_piece(vb, sq) is not None:
                    raise StrategyError(f"{name}: {pos_text(sq)}に駒があり通過できません")

        dest = get_piece(vb, end)
        if dest is not None and dest["owner"] == side:
            raise StrategyError(f"{name}: {pos_text(end)}には自軍の駒があり着けません")

        if m["promote"]:
            if not can_promote(kind, side, start, end):
                raise StrategyError(f"{name}: {kind}は{pos_text(start)}→{pos_text(end)}で成れません")
        elif must_promote(kind, side, end):
            raise StrategyError(f"{name}: {kind}は{pos_text(end)}では必ず成る必要があります")

        set_piece(vb, start, None)
        moved = dict(p)
        moved["moved"] = True
        set_piece(vb, end, moved)

    s["moves"] = [m for _, _, m in keyed]
    return s


# ============================================================
# 1ターンの判定
# ============================================================
def _capture(hands, side, kind):
    """side が kind を奪取（成駒は未成に戻して持ち駒へ）。"""
    hands[side][base_kind(kind)] += 1


def resolve_turn(board, hands, strategy_S, strategy_N):
    """
    戻り値: {"board": 新しい盤, "hands": 新しい持ち駒,
             "result": "continue" | "S_win" | "N_win" | "draw",
             "events": [{"phase": ..., "text": ...}, ...]}
    入力の board / hands は変更しない。
    """
    sS = validate_strategy(board, hands, strategy_S, "S")
    sN = validate_strategy(board, hands, strategy_N, "N")

    total_before = count_pieces(board, hands)
    events = []

    def ev(phase, text):
        events.append({"phase": phase, "text": text})

    b = copy_board(board)
    h = copy.deepcopy(hands)

    # ---- 移動駒を盤から外す（2図：静止駒だけの盤） ----
    movers = []
    for s in (sS, sN):
        for m in s["moves"]:
            p = get_piece(b, m["start"])
            movers.append({
                "id": p["id"],
                "side": p["owner"],
                "kind": p["kind"],
                "start": m["start"],
                "end": m["end"],
                "promote": m["promote"],
            })
            set_piece(b, m["start"], None)

    # ---- 1. drop戦 ----
    drop_map = {}
    for s in (sS, sN):
        for d in s["drops"]:
            drop_map.setdefault(d["pos"], []).append(d)

    for pos, lst in drop_map.items():
        if len(lst) == 2:
            sk, nk = lst[0]["kind"], lst[1]["kind"]  # lst[0] は南、lst[1] は北
            h["S"][sk] -= 1
            h["N"][nk] -= 1
            h["N"][sk] += 1
            h["S"][nk] += 1
            ev("drop", f"{pos_text(pos)}に両軍が打ち駒：交換して持ち駒に（南軍の{sk}は北軍へ、北軍の{nk}は南軍へ）")
            continue
        d = lst[0]
        if get_piece(b, pos) is not None:
            raise EngineError(f"drop戦: {pos_text(pos)}が空いていません")
        set_piece(b, pos, make_piece(d["kind"], d["side"], pos, state="打"))
        h[d["side"]][d["kind"]] -= 1
        ev("drop", f"{SIDE_NAME[d['side']]}が{pos_text(pos)}に{d['kind']}を打つ")

    # ---- 2. 交差戦（入れ替わり） ----
    crossed = set()
    for i in range(len(movers)):
        for j in range(i + 1, len(movers)):
            a, c = movers[i], movers[j]
            if a["side"] != c["side"] and a["start"] == c["end"] and a["end"] == c["start"]:
                _capture(h, c["side"], a["kind"])
                _capture(h, a["side"], c["kind"])
                crossed.update({a["id"], c["id"]})
                ev("cross", f"{pos_text(a['start'])}と{pos_text(a['end'])}で入れ替わり："
                            f"{SIDE_NAME[a['side']]}の{a['kind']}と{SIDE_NAME[c['side']]}の{c['kind']}を交換して持ち駒に")
    survivors = [m for m in movers if m["id"] not in crossed]

    # ---- 3. 迎撃戦（通過経路上の相手の打ち駒。到着地は対象外） ----
    after_intercept = []
    for m in survivors:
        hit = False
        for sq in squares_between(m["start"], m["end"]):
            t = get_piece(b, sq)
            if t is not None and t["state"] == "打" and t["owner"] != m["side"]:
                _capture(h, t["owner"], m["kind"])
                ev("intercept", f"{SIDE_NAME[m['side']]}の{m['kind']}（{pos_text(m['start'])}→{pos_text(m['end'])}）が"
                                f"{pos_text(sq)}の打ち駒に迎撃され、{SIDE_NAME[t['owner']]}の持ち駒に")
                hit = True
                break
        if not hit:
            after_intercept.append(m)

    # ---- 4. 到着地戦 ----
    by_end = {}
    for m in after_intercept:
        by_end.setdefault(m["end"], []).append(m)

    for end, lst in by_end.items():
        target = get_piece(b, end)
        if len(lst) >= 2:
            if len(lst) != 2 or lst[0]["side"] == lst[1]["side"] or target is not None:
                raise EngineError(f"到着地戦: {pos_text(end)}の到着状況が不正です")
            for m in lst:
                _capture(h, opposite(m["side"]), m["kind"])
            ev("arrival", f"{pos_text(end)}に両軍の移動駒が到着：{lst[0]['kind']}と{lst[1]['kind']}を交換して持ち駒に")
            continue

        m = lst[0]
        if target is not None and target["owner"] == m["side"]:
            raise EngineError(f"到着地戦: {pos_text(end)}に自軍の静止駒があります")
        if target is not None:
            _capture(h, m["side"], target["kind"])
            ev("arrival", f"{SIDE_NAME[m['side']]}の{m['kind']}が{pos_text(end)}で"
                          f"{SIDE_NAME[target['owner']]}の{target['kind']}を取る")
        else:
            ev("arrival", f"{SIDE_NAME[m['side']]}の{m['kind']}が{pos_text(end)}に着く")
        final_kind = PROMOTE_MAP[m["kind"]] if m["promote"] else m["kind"]
        set_piece(b, end, make_piece(final_kind, m["side"], end, pid=m["id"]))

    # ---- 確定：全駒を静止駒に ----
    for r in range(9):
        for c in range(9):
            p = b[r][c]
            if p is not None:
                p["state"] = "静止"
                p["pos"] = (9 - c, r + 1)
                p.pop("moved", None)

    total_after = count_pieces(b, h)
    if total_after != total_before:
        raise EngineError(f"駒の総数が変わりました: {total_before} → {total_after}")

    # ---- 勝敗判定（持ち駒に相手の王があるか） ----
    s_has = h["S"]["王"] > 0
    n_has = h["N"]["王"] > 0
    if s_has and n_has:
        result = "draw"
    elif s_has:
        result = "S_win"
    elif n_has:
        result = "N_win"
    else:
        result = "continue"

    return {"board": b, "hands": h, "result": result, "events": events}


# ============================================================
# デバッグ用の文字表示
# ============================================================
def board_to_text(board):
    lines = ["    9   8   7   6   5   4   3   2   1"]
    for r in range(9):
        cells = []
        for c in range(9):
            p = board[r][c]
            cells.append("・ " if p is None else ("▲" if p["owner"] == "S" else "▼") + p["kind"])
        lines.append(f"{r + 1}  " + " ".join(cells))
    return "\n".join(lines)