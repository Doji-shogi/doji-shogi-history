# python doji-33B.py

###############################################
import re
import unicodedata
import copy
import uuid



#######################################################11111111
#######################################################
# Python：盤と駒台 HTML に出力する関数
#######################################################

# ① タプル (hands_S, hands_N) → 辞書 {"S":{...}, "N":{...}} に変換
def convert_hands_to_counter(hands_tuple):
    hands_S, hands_N = hands_tuple
    kinds = ["歩","香","桂","銀","金","角","飛","王"]

    counter = {"S": {}, "N": {}}
    for k in kinds:
        counter["S"][k] = 0
        counter["N"][k] = 0

    # S側
    for piece in hands_S:
        kind = piece["kind"] if isinstance(piece, dict) else piece
        counter["S"][kind] += 1

    # N側
    for piece in hands_N:
        kind = piece["kind"] if isinstance(piece, dict) else piece
        counter["N"][kind] += 1

    return counter


# ② print_hands と同じ形式を HTML にする

def hands_to_html_N(hands, title="北（N）の持ち駒▼"):
    kinds = ["歩","香","桂","銀","金","角","飛","王"]

    n_line = "N（北）: " + "  ".join([f"{k}:{hands['N'][k]}" for k in kinds])

    html = []
    html.append('<div class="hands-box">')
    html.append(f'<div class="hands-title">{title}</div>')
    html.append(f'<div>{n_line}</div>')
    html.append('</div>')

    return "\n".join(html)


def hands_to_html_S(hands, title="南（S）の持ち駒▲"):
    kinds = ["歩","香","桂","銀","金","角","飛","王"]

    s_line = "S（南）: " + "  ".join([f"{k}:{hands['S'][k]}" for k in kinds])

    html = []
    html.append('<div class="hands-box">')
    html.append(f'<div class="hands-title">{title}</div>')
    html.append(f'<div>{s_line}</div>')
    html.append('</div>')

    return "\n".join(html)


# ③ board と hands_counter（辞書）を受け取る

def export_board_html(board, hands_counter, filename="board.html"):

    html = []
    html.append("""
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>同時手番将棋 盤表示</title>
<style>
  #board {
    display: grid;
    grid-template-columns: repeat(9, 40px);
    grid-template-rows: repeat(9, 40px);
    gap: 2px;
    margin: 20px 0;
  }
  .cell {
    width: 40px;
    height: 40px;
    border: 1px solid #888;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 18px;
  }
  .hands-box {
    border: 1px solid #444;
    padding: 10px;
    margin: 10px 0;
    width: 360px;
  }
  .hands-title {
    font-weight: bold;
    margin-bottom: 5px;
  }
</style>
</head>
<body>
""")

    # ★ 北の持ち駒だけ（盤の上）
    html.append(hands_to_html_N(hands_counter))
    
    # ★ 盤
    PROMOTED_KINDS = {"と", "杏", "圭", "全", "馬", "龍"}
    html.append('<div id="board">')

    for row in board:
        for cell in row:
            if cell is None:
                html.append('<div class="cell"></div>')
            else:
                owner = cell["owner"]
                kind = cell["kind"]
                mark = "▲" if owner == "S" else "▼"

                # ★ 成駒なら赤色で表示
                if kind in PROMOTED_KINDS:
                    disp = f'<span style="color:red">{mark}{kind}</span>'
                else:
                    disp = f'{mark}{kind}'
                html.append(f'<div class="cell">{disp}</div>') 
    html.append('</div>')

    # ★ 南の持ち駒だけ（盤の下）
    html.append(hands_to_html_S(hands_counter))
 
    html.append("""
</body>
</html>
""")

    with open(filename, "w", encoding="utf-8") as f:
        f.write("".join(html))

    # ★ 盤を自動表示
    import webbrowser
    webbrowser.open(filename)

###################################################
######################  辞書型盤の補助関数
###################################################

# 初期盤（辞書型）
def initial_board_dict():
    board = [[None for _ in range(9)] for _ in range(9)]
    # ★ここに初期配置を辞書型で入れる（既存の初期配置を移植）
    return board

def copy_board(board):
    return copy.deepcopy(board)


###############################################################
def copy_piece(piece):
    if piece is None:
        return None
    return {
        "owner": piece["owner"],
        "kind": piece["kind"],
        "state": piece.get("state", "静止"),
    }


###############################################################
# 打ち駒コマンド判定（例：歩*55）
###############################################################
def is_drop_command(s):
    return "*" in s

def validate_drop_format(s):
    if "*" not in s:
        return False, "打ち駒は『歩*55』のように * を使います"

    parts = s.split("*")
    if len(parts) != 2:
        return False, "打ち駒は『歩*55』の形式です"

    kind, rest = parts
    if len(rest) != 2 or not rest.isdigit():
        return False, "打ち駒の座標は 2 桁数字（例：55）で入力してください"

    return True, ""


###############################################################
# 打ち駒 print
###############################################################
def print_hands(hands, title="持ち駒"):
    print(f"=== {title} ===")
    print("  S（南）:", end=" ")
    for k in ["歩","香","桂","銀","金","角","飛","王"]:
        print(f"{k}:{hands['S'][k]}", end="  ")
    print()
    print("  N（北）:", end=" ")
    for k in ["歩","香","桂","銀","金","角","飛","王"]:
        print(f"{k}:{hands['N'][k]}", end="  ")
    print()
    print()






###############################################################22222222222222222
# 打ち駒コマンド解析（例：歩*55 → kind="歩", pos=(5,5))
###############################################################
def parse_drop_command(s, side):
    kind, rest = s.split("*")
    file = int(rest[0])
    rank = int(rest[1])
    return {
        "kind": kind,
        "pos": (file, rank),
        "side": side
    }

###############################################################2222222222222222
# 移動コマンド解析（例：角8822 → kind="角", start=(8,8), end=(2,2))
###############################################################
def parse_move_command(s, side):
    if len(s) != 5:
        raise ValueError("移動コマンドは 5 文字形式（例：角8822）で入力してください")

    kind = s[0]
    file1 = int(s[1])
    rank1 = int(s[2])
    file2 = int(s[3])
    rank2 = int(s[4])

    return {
        "kind": kind,
        "start": (file1, rank1),
        "end": (file2, rank2),
        "promote": False,
        "side": side
    }

#####################################################################
# -------------------------
# メッセージ辞書（将来の多言語対応を見据えて集約）
# -------------------------
MESSAGES = {
    "dragon_invalid": "龍は直線方向に任意の距離、または斜めに1マスだけ動けます",
    "horse_invalid": "馬は斜め方向に任意の距離、または前後左右のいずれかに1マスだけ動けます",
    "promoted_gold_invalid": "成駒は金と同じ動きのみ可能です",
    "path_blocked": "経路が遮られている",
    "destination_occupied": "到着地が自軍で占有されている",
    "no_piece": "出発地に駒がない",
    "not_owner": "出発地の駒が自分のものではない",
}
###############################################################3333333333333333333333
##################################################################
# ============================================================
# 盤表示（Dr.K仕様・辞書中心エンジン対応版）
# ============================================================

CELL_WIDTH = 6

PROMOTED_KINDS = {"と", "杏", "圭", "全", "馬", "龍"}

# 色
RED    = "\033[31m"
BLUE   = "\033[34m"
YELLOW = "\033[33m"
GREEN  = "\033[32m"
RESET  = "\033[0m"

def pad(s, width):
    return s + " " * max(0, width - len(s))

def piece_to_str(piece):
    if piece is None:
        return pad("　◇　", CELL_WIDTH)

    kind = piece["kind"]
    owner = piece["owner"]
    planned = piece.get("planned", None)

    # ▲ = S, ▼ = N
    mark = "▲" if owner == "S" else "▼"

    # 成駒は朱色
    if kind in PROMOTED_KINDS:
        disp = f"{RED}{mark}{kind}{RESET}"
    else:
        disp = f"{mark}{kind}"

    # planned の色付け
    if planned == "drop":
        disp = f"{BLUE}{disp}{RESET}"
    elif planned == "move_start":
        disp = f"{YELLOW}{disp}{RESET}"
    elif planned == "move_end":
        disp = f"{GREEN}{disp}{RESET}"

    return pad(f" {disp}　", CELL_WIDTH)

def print_board(board, title="盤"):
    print(f"=== {title} ===")

    # 列番号
    header = "     " + " 　".join(pad(str(f), CELL_WIDTH) for f in range(9, 0, -1))
    print(header)

    print(" +" + "-" * (CELL_WIDTH * 13) + "+")
    for row_idx, row in enumerate(board):
        rank_label = row_idx + 1
        line = f"{rank_label:>1} |"
        for cell in row:
            line += piece_to_str(cell) + " "
        line = line.rstrip() + " |"
        print(line)
    print("  +" + "-" * (CELL_WIDTH * 13) + "+")

# ============================================================
# 座標変換
# ============================================================

def in_board(pos):
    if not isinstance(pos, tuple) or len(pos) != 2:
        return False
    file, rank = pos
    return 1 <= file <= 9 and 1 <= rank <= 9

def pos_to_indices(pos):
    file, rank = pos
    row = rank - 1
    col = 9 - file
    return row, col

def indices_to_pos(row, col):
    rank = row + 1
    file = 9 - col
    return (file, rank)



####################################################444444444444444444444444444444
def empty_board():
    return [[None for _ in range(9)] for _ in range(9)]

###############################################################
# 盤のディープコピー
###############################################################
def copy_board(board):
    new_board = []
    for row in board:
        new_row = []
        for p in row:
            if p is None:
                new_row.append(None)
            else:
                new_row.append(p.copy())
        new_board.append(new_row)
    return new_board

###############################################################111111111111111111111111
# 持ち駒辞書（未成駒のみ）
###############################################################
def empty_hands():
    # 持ち駒は未成の基本種だけ
    kinds = ["歩","香","桂","銀","金","角","飛","王"]
    return {
        "S": {k: 0 for k in kinds},
        "N": {k: 0 for k in kinds},
    }


###############################################################
# 成り駒 → 未成駒（持ち駒で戻すときに使う）
###############################################################
def base_kind(kind):
    # 成角 → 馬
    if kind == "馬": return "角"
    # 成桂 → 圭
    if kind == "圭": return "桂"
    # 成銀 → 全
    if kind == "全": return "銀"
    # 成歩 → と
    if kind == "と": return "歩"
    # 成飛 → 龍
    if kind == "龍": return "飛"
    # 成香 → 杏
    if kind == "杏": return "香"
    return kind  # 未成はそのまま


###############################################################
# 捕獲処理（迎撃戦・交差戦・到着地戦で使う）
###############################################################
def capture_piece(hands, capturer_side, captured_piece):
    """
    captured_piece: {"kind": "...", "owner": "...", ...}
    capturer_side: "S" or "N"
    """
    # 成り駒なら未成に戻す
    base = base_kind(captured_piece["kind"])

    # 持ち駒に加算
    hands[capturer_side][base] += 1


###############################################################
# 打ち駒処理（手駒から盤面へ）
###############################################################
def hand_remove(hands, side, kind, n=1):
    if hands[side][kind] < n:
        raise ValueError(f"{side} の持ち駒 {kind} が不足しています")
    hands[side][kind] -= n


###############################################################
# 持ち駒表示（あなたのログ形式に合わせる）
###############################################################
def format_hands(hands):
    """
    ログ表示用：歩:8 香:0 桂:0 ...
    """
    order = ["歩","香","桂","銀","金","角","飛","王"]
    s = "  S（南）: " + "  ".join([f"{k}:{hands['S'][k]}" for k in order])
    n = "  N（北）: " + "  ".join([f"{k}:{hands['N'][k]}" for k in order])
    return s + "\n" + n


###############################################################
# 成駒変換テーブル（と・杏・圭・全・馬・龍）
###############################################################
PROMOTE_MAP = {
    "歩": "と",
    "香": "杏",
    "桂": "圭",
    "銀": "全",
    "角": "馬",
    "飛": "龍",
}

################################################################66666666666666666
###################################################################
# 駒辞書関連  make_piece
###################################################################
TOTAL_PIECES = 40

def make_piece(kind, owner, pos=None, promoted=False, state="静止", pid=None):
    return {
        "id": pid,          # 一意なID（後で付ける）
        "owner": owner,     # "S" or "N"
        "kind": kind,       # 駒種
        "promoted": promoted,
        "pos": pos,         # 盤上なら (file, rank)、持ち駒なら None
        "state": state,     # "静止" / "移動中" / "移動着" / "打"
    }

###############################################################
# 盤上に駒があるかどうかを判定する（辞書中心エンジン対応）
###############################################################
def has_piece_at(board, pos):
    """
    board: build_board() で作られた 9x9 の盤
    pos: (file, rank)
    """
    if not in_board(pos):
        return False

    row, col = pos_to_indices(pos)
    return board[row][col] is not None
###############################################################

###############################################################
# 2つの座標の差分（df, dr）を返す
###############################################################
def delta_from_positions(start, end):
    """
    start: (file, rank)
    end:   (file, rank)
    戻り値: (df, dr)
        df = end.file - start.file
        dr = end.rank - start.rank
    """
    sf, sr = start
    ef, er = end
    return ef - sf, er - sr

###############################################################
# 駒の前方向（dr）を返す
###############################################################
def owner_forward_direction(side):
    """
    side: "S" or "N"
    戻り値:
        南(S): -1
        北(N): +1
    """
    return -1 if side == "S" else +1



###########################################################
###########################################################
# start → end の途中のマスをすべて返す（直線・斜め）
###########################################################
def squares_between(start, end):
    """
    start: (file, rank)
    end:   (file, rank)
    戻り値: start と end の間にあるマスのリスト
    """

    sf, sr = start
    ef, er = end

    df = ef - sf
    dr = er - sr

    path = []

    # 同じマス
    if df == 0 and dr == 0:
        return path

    # 方向を決める
    step_f = 0 if df == 0 else (1 if df > 0 else -1)
    step_r = 0 if dr == 0 else (1 if dr > 0 else -1)

    # 飛車（縦・横）・角（斜め）・香（縦）
    # 直線または斜めでなければ途中マスは存在しない
    if not (df == 0 or dr == 0 or abs(df) == abs(dr)):
        return path

    # 1マスずつ進める
    f = sf + step_f
    r = sr + step_r

    while (f, r) != (ef, er):
        path.append((f, r))
        f += step_f
        r += step_r

    return path

###############################################################
# 強制成り判定（歩・香・桂が最終段に入る場合）
###############################################################
def must_promote_exec(start, end, side, piece):
    """
    start: (file, rank)
    end:   (file, rank)
    side: "S" or "N"
    piece: 駒辞書（kind を参照）
    """

    kind = piece["kind"]
    _, end_rank = end

    # 南(S)は rank が小さい方へ進む
    # 北(N)は rank が大きい方へ進む

    if side == "S":
        # 歩・香は 1段目に入ると強制成り
        if kind in ["歩", "香"] and end_rank == 1:
            return True
        # 桂は 1・2段目に入ると強制成り
        if kind == "桂" and end_rank <= 2:
            return True

    else:  # 北(N)
        # 歩・香は 9段目に入ると強制成り
        if kind in ["歩", "香"] and end_rank == 9:
            return True
        # 桂は 8・9段目に入ると強制成り
        if kind == "桂" and end_rank >= 8:
            return True

    return False

###############################################################
# 任意成り判定（成れるが強制ではない場合）
###############################################################
def can_promote_exec(start, end, side, piece):
    """
    start: (file, rank)
    end:   (file, rank)
    side: "S" or "N"
    piece: 駒辞書（kind を参照）
    """

    kind = piece["kind"]

    # 成れない駒
    if kind in ["金", "王"]:
        return False

    # 成駒は成れない
    if kind in ["と", "杏", "圭", "全", "馬", "龍"]:
        return False

    _, sr = start
    _, er = end

    # 南(S)の成りゾーンは 1〜3段
    # 北(N)の成りゾーンは 7〜9段

    if side == "S":
        in_zone_start = (sr <= 3)
        in_zone_end   = (er <= 3)
    else:
        in_zone_start = (sr >= 7)
        in_zone_end   = (er >= 7)

    # 成りゾーンに入る／出る／中で動くとき成れる
    return in_zone_start or in_zone_end



###############################################################
# 仮想盤で移動を適用する（フェーズ1専用・完全版）
###############################################################
def apply_move_virtual(move, side, board):
    kind = move["kind"]
    start = move["start"]
    end = move["end"]
    promote_flag = move.get("promote", False)

    srow, scol = pos_to_indices(start)
    erow, ecol = pos_to_indices(end)

    piece = board[srow][scol]
    if piece is None:
        return False, "移動元に駒がありません"

    # 成り処理
    new_kind = kind
    if promote_flag and kind in PROMOTE_MAP:
        new_kind = PROMOTE_MAP[kind]

    # 新しい駒辞書を作成（id を保持）
    new_piece = {
        "kind": new_kind,
        "owner": side,
        "pos": end,              # ← 修正①：文字列のまま
        "promoted": promote_flag,
        "state": "動",           # ← 修正②：仕様に合わせる
        "id": piece.get("id"),   # id はそのまま
    }

    # 移動元を空にする
    board[srow][scol] = None

    # 移動先に新しい駒を置く
    board[erow][ecol] = new_piece

    return True, ""



###############################################################
#########################################################################################
def validate_single_move(move, side, board):
    """
    同時手番将棋：作戦入力フェーズ専用の移動合法判定
    - 駒の動きが正しいかどうか
    - 自軍の情報だけで通過可能かどうかを判定する
    - 敵駒のいるマスは通過できない（着地は許可）
    - 自軍の打ち駒の上は通過も着地もできない
    - 自軍の移動着地の上は通過も着地もできない
    - 自軍の移動中は通過できる
    """

    kind  = move.get("kind")
    start = move.get("start")
    end   = move.get("end")

    if kind is None or start is None or end is None:
        return False, "move に start/end/kind が必要"

    # 盤外チェック
    if not in_board(start) or not in_board(end):
        return False, "盤外への移動はできない"

    # 出発地点の駒
    srow, scol = pos_to_indices(start)
    piece = board[srow][scol]

    if piece is None:
        return False, MESSAGES["no_piece"]

    if piece["owner"] != side:
        return False, MESSAGES["not_owner"]

    p_kind = piece["kind"]

    # 入力 kind と盤上の kind が一致しているか
    if kind != p_kind:
        return False, "出発地の駒種と move の kind が一致しない"

    # 到着地点
    erow, ecol = pos_to_indices(end)
    dest = board[erow][ecol]

    # ★ 自軍の駒がいるマスには着地できない
    if dest is not None and dest["owner"] == side:
        return False, MESSAGES["destination_occupied"]

    # ★ 敵駒がいるマスへの着地は許可（戦闘はフェーズで処理）
    # → ここでは禁止しない

    # ============================================================
    # ① 駒の動き（将棋と同じ）
    # ============================================================

    df, dr = delta_from_positions(start, end)
    abs_df = abs(df)
    abs_dr = abs(dr)
    forward = owner_forward_direction(side)

    # --- 成駒（別駒種） ---
    if p_kind in ("と", "杏", "圭", "全"):
        if side == "S":
            allowed = [(0,-1),(-1,-1),(1,-1),(-1,0),(1,0),(0,1)]
        else:
            allowed = [(0,1),(-1,1),(1,1),(-1,0),(1,0),(0,-1)]
        if (df,dr) not in allowed:
            return False, MESSAGES["promoted_gold_invalid"]

    elif p_kind == "龍":
        if not (df == 0 or dr == 0 or (abs_df == 1 and abs_dr == 1)):
            return False, MESSAGES["dragon_invalid"]

    elif p_kind == "馬":
        if not (abs_df == abs_dr or (abs_df == 1 and dr == 0) or (abs_dr == 1 and df == 0)):
            return False, MESSAGES["horse_invalid"]

    elif p_kind == "歩":
        if not (df == 0 and dr == forward):
            return False, "歩は前方に1歩しか動けない"

    elif p_kind == "香":
        if df != 0 or dr * forward <= 0:
            return False, "香は前方にしか進めない"

    elif p_kind == "桂":
        if not (abs_df == 1 and dr == forward * 2):
            return False, "桂は前方に2、左右に1の跳びのみ"

    elif p_kind == "銀":
        if side == "S":
            allowed = [(0,-1),(-1,-1),(1,-1),( -1,1),(1,1)]
        else:
            allowed = [(0,1),(-1,1),(1,1),( -1,-1),(1,-1)]
        if (df,dr) not in allowed:
            return False, "銀は前方3方向と後方斜め2方向にしか動けない"

    elif p_kind == "金":
        if side == "S":
            allowed = [(0,-1),(-1,-1),(1,-1),( -1,0),(1,0),(0,1)]
        else:
            allowed = [(0,1),(-1,1),(1,1),( -1,0),(1,0),(0,-1)]
        if (df,dr) not in allowed:
            return False, "金は前方3、左右、後方1にしか動けない"

    elif p_kind == "王":
        if max(abs_df,abs_dr) != 1:
            return False, "王は周囲1マスにしか動けない"

    elif p_kind == "飛":
        if df != 0 and dr != 0:
            return False, "飛は直線にしか動けない"

    elif p_kind == "角":
        if abs_df != abs_dr or abs_df == 0:
            return False, "角は対角線にしか動けない"

    # ============================================================
    # ② 通過可能判定（ルール準拠）
    # ============================================================

    path = squares_between(start, end)
    for pos in path:
        row, col = pos_to_indices(pos)
        p = board[row][col]

        if p is None:
            continue

        # ★ 敵駒が盤上にいるマスは通過不可
        if p["owner"] != side:
            return False, "敵駒が盤上にあるため通過できない"

        # ★ 自軍の打ち駒は通過不可（着地も不可）
        if p.get("planned") == "drop":
            return False, "自軍の打ち駒の上は通過できない"

        # ★ 自軍の移動着地は通過不可（着地も不可）
        if p.get("planned") == "move_end":
            return False, "自軍の着地地点は通過できない"

        # ★ 自軍の移動中は通過可能
        # planned="move_start" → OK

    return True, None

########################################################99999999999999999999999999
#######################################################
def normalize_text(s):
    """全角・半角を正規化し、空白を整える"""
    if s is None:
        return ""
    return unicodedata.normalize("NFKC", s).replace('　', ' ').strip()


#########################################################################

########################################################################

def ask_yes_no(prompt):
    """
    y/n を確実に取るための初心者向け入力
    - y, yes, Y, Yes, ｙ, Ｙ など全部OK
    - n, no も同様
    - それ以外は聞き直す
    """
    while True:
        a = input(prompt).strip().lower()
        if a in ("y", "yes", "ｙ", "はい"):
            return True
        if a in ("n", "no", "ｎ", "いいえ"):
            return False
        print("y または n で答えてください")

#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

def parse_drop_line(text, side):
    """
    初心者向け：打ち駒入力パーサ
    例：
        歩55
        歩 5 5
        香 9 3
    戻り値：
        {"kind":駒, "pos":(file, rank)}
        失敗時 None
    """
    s = normalize_text(text)

    # パターン1： 駒 + 2桁数字（例：歩55）
    m = re.match(r'^(.)(\d{2})$', s)
    if m:
        kind = m.group(1)
        digits = m.group(2)
        f, r = map(int, list(digits))
        return {"kind": kind, "pos": (f, r)}

    # パターン2： 駒 + 数字 + 数字（空白ありOK）
    m2 = re.match(r'^(.)(\d)\s*(\d)$', s)
    if m2:
        kind = m2.group(1)
        f = int(m2.group(2))
        r = int(m2.group(3))
        return {"kind": kind, "pos": (f, r)}

    return None
########################################################################
###############################################################00000000000000000000
# 駒の行動優先順位（initiative）を返す（と・杏・圭・全 対応版）
###############################################################
def piece_initiative(kind):
    table = {
        "歩": 10,
        "香": 20,
        "桂": 30,
        "銀": 40,
        "と": 42,
        "杏": 44,
        "圭": 46,
        "全": 48,
        "金": 50,
        "角": 60,
        "飛": 70,
        "馬": 80,
        "龍": 90,
        "王": 100,
    }
    return table.get(kind, 0)

##########################################################
############################################################
# 打ち駒の合法判定（修正版：二歩禁止を含む）
############################################################
def validate_single_drop(drop, side, board, hands):
    """
    drop : {"kind": "歩", "pos": "5五"}
    side : "S" or "N"
    board : 仮想盤（1図）
    hands : 仮想持ち駒（辞書型）
    """

    kind = drop["kind"]
    pos  = drop["pos"]

    # --- 1. 手駒チェック ---
    if hands[side].get(kind, 0) <= 0:
        return False, f"手駒に {kind} がありません"

    # --- 2. 打ち先が盤内か ---
    row, col = pos_to_indices(pos)
    if not (0 <= row < 9 and 0 <= col < 9):
        return False, "盤外には打てません"

    # --- 3. 打ち先が空であること ---
    if board[row][col] is not None:
        return False, "その地点には駒があります（occupied）"

    # --- 4. 二歩禁止（歩のみ） ---
    if kind == "歩":
        # 同じ筋（col）に自軍の歩が存在するか
        for r in range(9):
            p = board[r][col]
            if p is not None and p["owner"] == side and p["kind"] == "歩":
                return False, "二歩禁止：同じ筋に自軍の歩があります"

    # --- 5. その他の禁じ手（必要なら追加） ---
    # 例：歩は敵陣最終段に打てない、桂は2段目に打てない等
    # 今は省略（あなたの仕様に合わせて後で追加可能）

    return True, "OK"


############################################################
# dropフェーズ：作戦入力（完全版）
############################################################
def phase1_collect_strategy_drop(side, board, hands):
    #print("手駒からの打ち駒＞ （例：歩５５）空行で終了")

    drops = []
    used_positions = set()

    # 仮想盤（1図用）
    virtual_board = copy_board(board)
    virtual_hands = copy.deepcopy(hands)

    while True:
        s = input(f"{side} 打ち drop> ").strip()
        if s == "":
            break

        # パース（あなたの簡易形式：歩55）
        drop = parse_drop_line(s, side)
        if drop is None:
            print("× 打ち駒は『歩５５』の形式です")
            continue

        kind = drop["kind"]
        pos  = drop["pos"]

        # --- A. 同地点禁止 ---
        if pos in used_positions:
            print("× 同じ地点に複数の指示はできません")
            continue

        # --- B. 合法判定（修正版） ---
        ok, msg = validate_single_drop(drop, side, virtual_board, virtual_hands)
        if not ok:
            print("×", msg)
            continue

        # --- C. 合法 → 採用 ---
        drops.append({"kind": kind, "pos": pos, "side": side})
        used_positions.add(pos)

        # 仮想盤に planned="drop" を付ける（1図用）
        row, col = pos_to_indices(pos)
        virtual_board[row][col] = {
            "kind": kind,
            "owner": side,
            "pos": pos,
            "promoted": False,
            "state": "打", 
            "planned": "drop",
            "id": uuid.uuid4().hex, 
        } 



        # 持ち駒を減らす（辞書型）
        virtual_hands[side][kind] -= 1

        # --- D. 最大3手制限 ---
        if len(drops) >= 3:
            print("（3手入力済み）")
            break

    return drops, virtual_board, virtual_hands

############################################################
# moveフェーズ：作戦入力（完全版）
# drop＋move 合計3手の統合制限に対応
############################################################
def phase1_collect_strategy_move(side, board_after_drop, hands_after_drop, drops_count):
    """
    side : "S" or "N"
    board_after_drop : drop入力後の仮想盤（1図）
    hands_after_drop : drop入力後の仮想持ち駒
    drops_count : dropフェーズで入力した手数（0〜3）
    """

    print("移動駒＞ （例：角8822）空行で終了")

    moves = []
    used_positions = set()

    # --- A. drop＋move 合計3手の残り手数 ---
    max_moves_allowed = 3 - drops_count
    if max_moves_allowed <= 0:
        print("（dropで3手使ったため、moveは入力できません）")
        return moves, board_after_drop

    # 仮想盤（1図用）
    virtual_board = copy_board(board_after_drop)

    while True:
        s = input(f"{side} move> ").strip()
        if s == "":
            break

        # ★ parse_move_command に一本化 ★
        try:
            move = parse_move_command(s, side)
        except Exception:
            print("× 移動は『角8822』形式です")
            continue

        kind  = move["kind"]
        start = move["start"]
        end   = move["end"]

        # --- B. 同地点禁止（start も end も禁止） ---
        if start in used_positions or end in used_positions:
            print("× 同じ地点に複数の指示はできません")
            continue

        # --- C. 合法判定 ---
        ok, msg = validate_single_move(move, side, virtual_board)
        if not ok:
            print("×", msg)
            continue

        # --- D. 成り判定 ---
        piece_row, piece_col = pos_to_indices(start)
        piece = virtual_board[piece_row][piece_col]
        promote_flag = False

        if must_promote_exec(start, end, side, piece):
            promote_flag = True
        else:
            if can_promote_exec(start, end, side, piece):
                ans = ask_yes_no("成りますか？ (y/n): ")
                promote_flag = ans

        move["promote"] = promote_flag
        move["side"] = side

        # --- E. 採用 ---
        moves.append(move)
        used_positions.add(start)
        used_positions.add(end)

        # 仮想盤に planned を付ける（1図用）
        srow, scol = pos_to_indices(start)
        erow, ecol = pos_to_indices(end)

        # 移動開始
        if virtual_board[srow][scol] is not None:
            virtual_board[srow][scol]["planned"] = "move_start"

        # apply_move_virtual で移動適用
        ok2, msg2 = apply_move_virtual(move, side, virtual_board)
        if not ok2:
            print("×", msg2)
            continue

        # 移動着地
        if virtual_board[erow][ecol] is not None:
            virtual_board[erow][ecol]["planned"] = "move_end"

        # --- F. drop＋move 合計3手の統合制限 ---
        if len(moves) >= max_moves_allowed:
            print(f"（合計3手のうち、moveは {max_moves_allowed} 手入力済み）")
            break

    # initiative順に並べ替え
    moves.sort(key=lambda m: piece_initiative(m["kind"]), reverse=True)

    return moves, virtual_board


############################################################
# フェーズ1：作戦入力（drop＋move）完全版
# - drop＋move 合計3手
# - start重複禁止
# - end重複禁止
# - 同一ターン二重移動禁止（validate_moves）
# - initiative順
# - 仮想盤（1図）表示
# - ファイナルアンサー方式
############################################################
def phase1_collect_strategy(side, board, hands):

    while True:  # ゴーアラウンド（やり直し）
        print("\n=== 作戦入力フェーズ（drop＋move） ===")

        ############################################################
        # A. drop フェーズ
        ############################################################
        print("手駒からの打ち駒＞ （例：歩５５）空行で終了")
        drops, board_after_drop, hands_after_drop = phase1_collect_strategy_drop(
            side, board, hands
        )
        drops_count = len(drops)

        ############################################################
        # B. move フェーズ
        ############################################################
        print("移動駒＞ （例：角8822）空行で終了")

        moves = []
        used_starts = set()
        used_ends   = set()

        max_moves_allowed = 3 - drops_count
        virtual_board = copy_board(board_after_drop)

        if max_moves_allowed <= 0:
            print("（dropで3手使ったため、moveは入力できません）")

        else:
            while True:
                s = input(f"{side} move> ").strip()

                # reset
                if s.lower() == "reset":
                    print("作戦入力をやり直します（drop＋move 全消去）")
                    break

                if s == "":
                    break

                # parse
                try:
                    move = parse_move_command(s, side)
                except Exception:
                    print("× 移動は『角8822』形式です")
                    continue

                kind  = move["kind"]
                start = move["start"]
                end   = move["end"]

                # start重複禁止
                if start in used_starts:
                    print("× 同じ駒を複数回動かすことはできません")
                    continue

                # end重複禁止
                if end in used_ends:
                    print("× 同じ地点に複数の指示はできません")
                    continue

                # initiative順
                if moves:
                    prev_ini = piece_initiative(moves[-1]["kind"])
                    curr_ini = piece_initiative(kind)
                    if curr_ini > prev_ini:
                        print("× 強い駒は弱い駒より先に入力してください（initiative順）")
                        continue

                # 合法判定（単一移動）
                ok, msg = validate_single_move(move, side, virtual_board)
                if not ok:
                    print("×", msg)
                    continue

                # 成り判定
                srow, scol = pos_to_indices(start)
                piece = virtual_board[srow][scol]
                promote_flag = False

                if must_promote_exec(start, end, side, piece):
                    promote_flag = True
                else:
                    if can_promote_exec(start, end, side, piece):
                        ans = ask_yes_no("成りますか？ (y/n): ")
                        promote_flag = ans

                move["promote"] = promote_flag
                move["side"] = side

                # 採用
                moves.append(move)
                used_starts.add(start)
                used_ends.add(end)

                # 仮想盤更新（1図用）
                virtual_board[srow][scol]["planned"] = "move_start"
                ok2, msg2 = apply_move_virtual(move, side, virtual_board)
                if not ok2:
                    print("×", msg2)
                    continue

                erow, ecol = pos_to_indices(end)
                virtual_board[erow][ecol]["planned"] = "move_end"

                # 手数制限
                if len(moves) >= max_moves_allowed:
                    print(f"（合計3手のうち、moveは {max_moves_allowed} 手入力済み）")
                    break

        ############################################################
        # C. validate_moves（同一ターン二重移動禁止）
        ############################################################
        if side == "S":
            ok, msg = validate_moves(board, moves_S=moves, moves_N=[])
        else:
            ok, msg = validate_moves(board, moves_S=[], moves_N=moves)

        if not ok:
            print("× 移動作戦が不正です:", msg)
            print("作戦入力をやり直します…")
            continue  # ゴーアラウンド

        ############################################################
        # D. 1図（仮想盤）表示
        ############################################################
        print("\n=== 1図（仮想盤） ===")
        print_board(virtual_board)

        ############################################################
        # E. ファイナルアンサー
        ############################################################
        print("\n=== 作戦入力確認（ファイナルアンサー） ===")
        print("drop:", drops)
        print("move:", [(m["kind"], m["start"], m["end"], m["promote"]) for m in moves])

        ans = ask_yes_no("これでよいですか？ (y/n): ")
        if ans:
            return {
                "drops": drops,
                "moves": moves,
                "board": virtual_board,
                "hands": hands_after_drop
            }

        print("作戦入力をやり直します…")


##########################################################aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
##########################################################
# 作戦図（1図）生成
##########################################################
def make_strategy_diagram(board0, moves, drops):
    diagram = [[None for _ in range(9)] for _ in range(9)]

    # 静止駒をそのまま記号化
    for r in range(9):
        for c in range(9):
            piece = board0[r][c]
            if piece is None:
                diagram[r][c] = "・"
            else:
                owner = piece["owner"]
                kind  = piece["kind"]
                diagram[r][c] = ("▲" if owner == "S" else "▼") + kind

    # 移動駒：出発地点「出」、到着地点「着」
    for mv in moves:
        sr, sc = pos_to_indices(mv["start"])
        er, ec = pos_to_indices(mv["end"])
        diagram[sr][sc] = "出"
        diagram[er][ec] = "着"

    # 打ち駒：位置に「打」
    for dp in drops:
        r, c = pos_to_indices(dp["pos"])
        diagram[r][c] = "打"

    return diagram


##############################################################
def print_diagram(diagram):
    print("     9    8    7    6    5    4    3    2    1")
    print(" +------------------------------------------------------------------------------+")
    for r in range(9):
        row_str = f"{r+1} | "
        for c in range(9):
            cell = diagram[r][c]
            row_str += f"{cell:3} "
        row_str += "|"
        print(row_str)
    print(" +------------------------------------------------------------------------------+")



###########################################################
# 入力チェック：移動作戦の正当性を検証する（完成版）
############################################################
def validate_moves(board1, moves_S, moves_N):
    """
    board1 : ターン開始時の盤（1図）
    moves_S, moves_N : 移動作戦リスト
        例：{"start": "5五", "end": "5六", "promote": False}

    戻り値：
        (True, "OK")  または  (False, "理由")
    """

    all_moves = moves_S + moves_N

    # --- 0. 同一ターンで end から再度動かすことを禁止 ---
    #ends_seen = set(mv["end"] for mv in all_moves)
    #for mv in all_moves:
    #    if mv["start"] in ends_seen:
    #        return False, f"同一ターンで end から再度動かしている: {mv['start']}"

    # --- 1. start位置の重複チェック（同じ駒を二重に動かさない） ---
    starts_seen = set()
    for mv in all_moves:
        if mv["start"] in starts_seen:
            return False, f"同じstart位置が重複: {mv['start']}"
        starts_seen.add(mv["start"])

    # --- 2. 各移動の妥当性チェック ---
    for mv in all_moves:
        start = mv["start"]
        end   = mv["end"]

        # start が盤内か
        r, c = pos_to_indices(start)
        if not (0 <= r < 9 and 0 <= c < 9):
            return False, f"start位置が盤外: {start}"

        piece = board1[r][c]
        if piece is None:
            return False, f"start位置に駒が存在しない: {start}"

        # owner が一致しているか
        expected_owner = "S" if mv in moves_S else "N"
        if piece["owner"] != expected_owner:
            return False, f"owner不一致: {start} の駒は {piece['owner']}"

        # end が盤内か
        er, ec = pos_to_indices(end)
        if not (0 <= er < 9 and 0 <= ec < 9):
            return False, f"end位置が盤外: {end}"

        # promote が True/False のいずれか
        if mv.get("promote") not in (True, False, None):
            return False, f"promote値が不正: {mv.get('promote')}"

    return True, "OK"



############################################################
## 2図生成関数（静止駒だけの盤・id 非依存版）
############################################################
def make_board2_static_only(board1, moves_S, moves_N):
    """
    2図生成：静止駒だけの盤を作る。
    移動駒は盤から消す前に moving_pieces に保存する。
    ※ 静止駒には id を要求しない（id 非依存設計）
    """

    board2 = copy_board(board1)
    moving_pieces = []

    # --- 1. 移動駒の抽出 ---
    for mv in moves_S + moves_N:
        start = mv["start"]
        r, c = pos_to_indices(start)
        piece = board2[r][c]
        if piece is None:
            continue

        # ★ id が無ければ新規発行（移動駒だけ id を保証）
        pid = piece.get("id")
        if pid is None:
            pid = uuid.uuid4().hex
            piece["id"] = pid  # 盤側にも書き戻す（以降の戦闘フェーズで必要）

        moving_pieces.append({
            "id": pid,
            "side": piece["owner"],
            "kind": piece["kind"],
            "promoted": piece.get("promoted", False),
            "start": mv["start"],
            "end": mv["end"],
            "promote": mv.get("promote", False),
        })

        # 移動駒は盤から消す
        board2[r][c] = None

    # --- 2. 静止駒の state と pos を整える（id は不要） ---
    for r in range(9):
        for c in range(9):
            piece = board2[r][c]
            if piece is not None:
                piece["state"] = "静"
                piece["pos"] = indices_to_pos(r, c)
                # ★ 静止駒には id を要求しない（参照しない）

    return board2, moving_pieces


##################################
#3図生成関数
#######################################
def make_board3_static_plus_drop(board2, board1):
    """
    board2 : 2図（静止駒だけ）
    board1 : drop戦後の盤（静止駒＋打ち駒＋移動駒）
    目的：2図にドロップ駒だけを載せて3図を作る
    """

    board3 = copy_board(board2)

    for r in range(9):
        for c in range(9):
            p1 = board1[r][c]
            p2 = board2[r][c]

            # board1 に駒があり board2 に駒がない → それはドロップ駒
            if p1 is not None and p2 is None:
                # ただし移動駒は除外（state="移動中"）
                if p1.get("state") != "移動中":
                    board3[r][c] = copy_piece(p1)

    return board3

##################################
# 4図生成関数
#######################################
def make_board4_after_intercept(board3):
    """
    board3 : 3図（静止駒＋ドロップ駒）
    目的：3図の駒をすべて静止駒化し、到着地戦の基盤盤（4図）を作る
    """

    board4 = copy_board(board3)

    for r in range(9):
        for c in range(9):
            p = board4[r][c]
            if p is not None:
                # ドロップ駒も含めてすべて静止駒化
                p["state"] = "静止"

    return board4




################22222222222222222222222222222222222222222222222
def process_turn(state):
    """
    state: ゲーム全体の状態をまとめたオブジェクト/辞書
      - pieces: 盤上の全駒（静止＋移動）
      - hands:  持ち駒
      - commands_S, commands_N: 南北の指示（打つ・移動）
    """

    # 0. ターン開始時点で駒数チェック
    check_piece_count(state)

    # 1. drop戦（打ち駒の処理）
    phase_drop(state)
    check_piece_count(state)

    # 2. 交差戦（A→B と B→A の入れ替わり）
    phase_cross(state)
    check_piece_count(state)

    # 3. 迎撃戦（移動経路上の敵打ち駒による迎撃）
    phase_intercept(state)
    check_piece_count(state)

    # 4. 到着地戦（到着地での衝突・静止駒との衝突）
    phase_arrival(state)
    check_piece_count(state)

    # 5. 戦闘後の盤と持ち駒を確定
    finalize_board_and_hands(state)
    check_piece_count(state)

    # 6. 勝敗判定
    result = judge_result(state)
    return result
#####################################################################
#############################111111111111111111111111111111111111111111111111111111111111111111
###############################
#　build_initial_board  普通の将棋　　A版
###############################
def build_initial_board():
    board = empty_board()

    # --- 北(N) 上段 ---
    north_back = [
        ("香", 9, 1), ("桂", 8, 1), ("銀", 7, 1), ("金", 6, 1),
        ("王", 5, 1),
        ("金", 4, 1), ("銀", 3, 1), ("桂", 2, 1), ("香", 1, 1)
    ]
    north_2nd = [("角", 8, 2), ("飛", 2, 2)]
    north_pawns = [("歩", f, 3) for f in range(1, 10)]

    # --- 南(S) 下段 ---
    south_back = [
        ("香", 1, 9), ("桂", 2, 9), ("銀", 3, 9), ("金", 4, 9),
        ("王", 5, 9),
        ("金", 6, 9), ("銀", 7, 9), ("桂", 8, 9), ("香", 9, 9)
    ]
    south_2nd = [("飛", 8, 8), ("角", 2, 8)]
    south_pawns = [("歩", f, 7) for f in range(1, 10)]

    # まとめて配置
    for kind, f, r in (
        north_back + north_2nd + north_pawns +
        south_back + south_2nd + south_pawns
    ):
        row, col = pos_to_indices((f, r))
        board[row][col] = make_piece(
            kind=kind,
            owner="N" if r <= 3 else "S",
            pos=(f, r),
            promoted=False,
            state="静止",
            pid=str(uuid.uuid4())
        )

    return board


##############################
#  build_initial_hands　　普通の将棋　　A版
##############################

def build_initial_hands():
    return empty_hands()

#--------------------------------------------------------------------

###############################
#　build_initial_board   テスト用 
###############################

def build_initial_board_B():
    board = empty_board()

    # --- 北(N) 上段 ---
    north_back = [
        ("香", 9, 1), ("桂", 8, 1), ("銀", 7, 1), ("金", 6, 1),
        ("王", 5, 1),
        ("金", 4, 1), ("銀", 3, 1), ("桂", 2, 1), ("香", 1, 1)
    ]
    north_2nd = [("飛", 8, 2), ("角", 2, 2)]
    # 歩は置かない north_pawns = [("歩", f, 3)]

    # --- 南(S) 下段 ---
    south_back = [
        ("香", 1, 9), ("桂", 2, 9), ("銀", 3, 9), ("金", 4, 9),
        ("王", 5, 9),
        ("金", 6, 9), ("銀", 7, 9), ("桂", 8, 9), ("香", 9, 9)
    ]
    south_2nd = [("角", 8, 8), ("飛", 2, 8)]
    # 歩は置かない south_pawns = [("歩", f, 7)]

    # --- まとめて配置（歩以外） ---
    for kind, f, r in (
        north_back + north_2nd +
        south_back + south_2nd
    ):
        row, col = pos_to_indices((f, r))
        board[row][col] = make_piece(
            kind=kind,
            owner="N" if r <= 3 else "S",
            pos=(f, r),
            promoted=False,
            state="静止",
            pid=str(uuid.uuid4())
        )

    return board




##############################
#  build_initial_hands　　テスト用
##############################

def build_initial_hands_B():
    hands = empty_hands()

    # 歩を全部持ち駒にする（南9枚、北9枚）
    hands["S"]["歩"] = 9
    hands["N"]["歩"] = 9

    return hands



#====================================================================
###########################
# apply_drop_battle_phase
###########################
def apply_drop_battle_phase(board2, hands0, drops_S, drops_N):
    """
    board2 : 2図（静止駒だけの盤）
    hands0 : ターン開始時の持ち駒
    drops_S, drops_N : 打ち駒コマンド
    """

    board3 = copy_board(board2)
    hands1 = copy.deepcopy(hands0)

    # --- 1. 同地点打ちの検出 ---
    drop_map = {}
    for d in drops_S:
        drop_map.setdefault(d["pos"], []).append(("S", d))
    for d in drops_N:
        drop_map.setdefault(d["pos"], []).append(("N", d))

    # --- 2. 同地点打ち合い（両者捕虜） ---
    for pos, lst in drop_map.items():
        if len(lst) == 2:
            side_s, d_s = lst[0]
            side_n, d_n = lst[1]

            s_kind = d_s["kind"]
            n_kind = d_n["kind"]

            hands1["N"][s_kind] += 1
            hands1["S"][n_kind] += 1

            hands1["S"][s_kind] -= 1
            hands1["N"][n_kind] -= 1

            continue

        # --- 3. 片側だけの打ち駒 ---
        side, d = lst[0]
        row, col = pos_to_indices(pos)

        kind = d["kind"]

        board3[row][col] = {
            "id": uuid.uuid4().hex, 
            "kind": kind,
            "owner": side,
            "promoted": False,
            "state": "打",
            "pos": pos
        }

        hands1[side][kind] -= 1

    return board3, hands1









########################################################
#  apply_cross_battle_phase（完全版）
########################################################
def apply_cross_battle_phase(board_after_drop, hands_after_drop, moving_pieces):
    """
    board_after_drop : drop戦後の盤（辞書型）
    hands_after_drop : drop戦後の持ち駒（辞書型）
    moving_pieces    : 移動コマンド（辞書型）
    """

    board_cross = copy_board(board_after_drop)
    hands_cross = copy.deepcopy(hands_after_drop)

    # 交差戦で捕まるペア
    to_capture = []

    # --- 1. 交差戦の検出 ---
    for i in range(len(moving_pieces)):
        for j in range(i + 1, len(moving_pieces)):
            mv1 = moving_pieces[i]
            mv2 = moving_pieces[j]

            # A→B と B→A の入れ替わり
            if mv1["start"] == mv2["end"] and mv1["end"] == mv2["start"]:
                to_capture.append((mv1, mv2))

    # --- 2. 捕獲処理 ---
    for mv1, mv2 in to_capture:

        # mv1 を mv2 側が捕獲
        capturer_side_mv2 = mv2["side"]   # mv2 の側が捕獲者
        captured_kind_mv1 = base_kind(mv1["kind"])
        hands_cross[capturer_side_mv2][captured_kind_mv1] += 1

        # mv2 を mv1 側が捕獲
        capturer_side_mv1 = mv1["side"]
        captured_kind_mv2 = base_kind(mv2["kind"])
        hands_cross[capturer_side_mv1][captured_kind_mv2] += 1

        # moving_pieces から除外
        if mv1 in moving_pieces:
            moving_pieces.remove(mv1)
        if mv2 in moving_pieces:
            moving_pieces.remove(mv2)

    # board は drop戦後のまま（交差戦では盤面を変えない）
    return board_cross, hands_cross, moving_pieces



###################################################################
#  apply_intercept_battle_phase  （完全版）
###################################################################
def apply_intercept_battle_phase(board3, hands1, moving_pieces):
    """
    - 成り駒捕獲対応（base_kind）
    - 持ち駒辞書は未成駒のみ
    - board は迎撃戦では変化させない
    - moving_pieces は破壊せず、新しい survivors を返す
    - デバッグログ強化
    """

    board_after = copy_board(board3)
    hands_after = copy.deepcopy(hands1)

    captured = []     # 捕獲された移動駒
    survivors = []    # 生存する移動駒

    print("\n--- apply_intercept_battle_phase START ---")
    print(f"initial moving_pieces ({len(moving_pieces)}):")
    for i, mv in enumerate(moving_pieces):
        print(f"  [{i}] {mv['side']} {mv['kind']} {mv['start']}→{mv['end']} promote={mv.get('promote')}")

    for mv in moving_pieces:
        side  = mv["side"]
        kind  = mv["kind"]
        start = mv["start"]
        end   = mv["end"]

        print(f"\nChecking mover: {side} {kind} {start}→{end}")

        path = squares_between(start, end)
        print(f"  path ({len(path)}): {path}")

        intercepted = False

        for sq in path:
            # 座標変換
            try:
                row, col = pos_to_indices(sq)
            except Exception as e:
                print(f"  pos_to_indices error for {sq}: {e}")
                continue

            if not (0 <= row < 9 and 0 <= col < 9):
                print(f"  skip out-of-board sq {sq} -> ({row},{col})")
                continue

            target = board_after[row][col]
            print(f"  check sq {sq} -> ({row},{col}) target={target}")

            if target is None:
                continue

            state = target.get("state")
            owner = target.get("owner")
            kind_on_sq = target.get("kind")
            print(f"    target state={state} owner={owner} kind={kind_on_sq}")

            # 打ち駒でなければ迎撃不可
            if state != "打":
                print("    not a drop; skip")
                continue

            # 自軍の打ち駒なら迎撃不可
            if owner == side:
                print("    drop is own side; skip")
                continue

            # ★ 迎撃成立 ★
            enemy = owner  # 打ち駒の側が捕獲者

            # 成り駒は未成に戻す
            base = base_kind(kind)
            hands_after[enemy][base] += 1

            print(f"    intercepted by drop at {sq}: add {base} to {enemy} hands")

            captured.append(mv)
            intercepted = True
            break

        if not intercepted:
            survivors.append(mv)
            print("  mover survives")

    print("\nCaptured movers count:", len(captured))
    for mv in captured:
        print("  captured:", mv['side'], mv['kind'], mv['start'], "→", mv['end'])

    print("Survivors count:", len(survivors))
    for mv in survivors:
        print("  survivor:", mv['side'], mv['kind'], mv['start'], "→", mv['end'])

    print("--- apply_intercept_battle_phase END ---\n")

    return board_after, hands_after, survivors





#############################################
# apply_arrival_battle_phase （完全版）
#############################################
def apply_arrival_battle_phase(board4, hands2, moving_pieces):

    board_after = copy_board(board4)
    hands_after = copy.deepcopy(hands2)

    # 同地点複数到着の検出
    end_map = {}
    for mv in moving_pieces:
        end = mv["end"]
        end_map.setdefault(end, []).append(mv)

    survivors = []

    # --- 同地点複数到着 → 全滅 ---
    for end, lst in end_map.items():
        if len(lst) >= 2:
            # そのマスに到着した全員が、相手側の持ち駒になる
            for mv in lst:
                side = mv["side"]
                kind = mv["kind"]
                enemy = "N" if side == "S" else "S"

                base = base_kind(kind)  # 成り駒は未成に戻す
                hands_after[enemy][base] += 1

            # マスは空になる
            erow, ecol = pos_to_indices(end)
            board_after[erow][ecol] = None

    # --- 単独到着 ---
    for end, lst in end_map.items():
        if len(lst) != 1:
            continue  # ここは複数到着で処理済み

        mv = lst[0]
        side = mv["side"]
        kind = mv["kind"]
        promote = mv.get("promote", False)

        erow, ecol = pos_to_indices(end)
        target = board_after[erow][ecol]

        # 成り判定
        final_kind = PROMOTE_MAP[kind] if promote else kind

        # 空マス → そのまま静止駒として配置
        if target is None:
            board_after[erow][ecol] = {
                "id": mv["id"],
                "kind": final_kind,
                "owner": side,
                "promoted": promote,
                "state": "静止",
                "pos": end,
            }
            survivors.append(mv)
            continue

        # 敵静止駒 → 戦闘して捕獲
        if target["owner"] != side:
            captured_kind = target["kind"]
            base = base_kind(captured_kind)  # 成り駒なら未成に戻す
            hands_after[side][base] += 1

            board_after[erow][ecol] = {
                "id": mv["id"],
                "kind": final_kind,
                "owner": side,
                "promoted": promote,
                "state": "静止",
                "pos": end,
            }
            survivors.append(mv)
            continue

        # 味方静止駒（本来は起こらない想定）
        survivors.append(mv)

    return board_after, hands_after, survivors







###################################################################
#finalize_board_and_hands_phase 
###################################################################
def finalize_board_and_hands_phase(board_after, hands_after):
    """
    board_after : 到着地戦まで終わった盤（辞書型）
    hands_after : 到着地戦まで終わった持ち駒（辞書型）

    戻り値:
        board_final : 次ターン開始用の盤（辞書型）
        hands_final : 次ターン開始用の持ち駒（辞書型）
    """

    # --- 1. 盤上の駒の state をすべて "静止" に統一し、pos を正しく更新 ---
    pieces = []  # 盤上の駒を一度集める

    for r in range(9):
        for c in range(9):
            piece = board_after[r][c]
            if piece is None:
                continue

            # state を静止に統一
            piece["state"] = "静止"

            # pos を正しい座標文字列に更新
            piece["pos"] = indices_to_pos(r, c)

            pieces.append(piece)

    # --- 2. 新しい盤を作り直す（辞書型 board の整合性を保証） ---
    board_final = [[None for _ in range(9)] for _ in range(9)]

    for piece in pieces:
        r, c = pos_to_indices(piece["pos"])
        board_final[r][c] = piece

    # --- 3. 持ち駒はそのまま（非成り）で維持する ---
    # 成り解除は戦闘時に済んでいるため、ここでは何もしない
    hands_final = copy.deepcopy(hands_after)

    # --- 4. 全駒数チェック（40枚でなければバグ） ---
    count_board = sum(1 for r in range(9) for c in range(9) if board_final[r][c] is not None)
    count_hands = sum(hands_final["S"].values()) + sum(hands_final["N"].values())
    total = count_board + count_hands

    if total != 40:
        print("【警告】駒の総数が 40 枚ではありません:", total)


    
    # export_board_html(board_final, hands_final)

    return board_final, hands_final

###======================================================================
##########################################################222222222222222222222222222222
def debug_print_hands(label, hands):
    print(f"\n--- {label} ---")
    print("S:", hands["S"])
    print("N:", hands["N"])
    total = sum(hands["S"].values()) + sum(hands["N"].values())
    print(f"TOTAL HANDS = {total}\n")


def debug_count_board(label, board):
    count = sum(1 for r in range(9) for c in range(9) if board[r][c] is not None)
    print(f"--- {label}: BOARD PIECES = {count} ---")
    return count

def debug_board_and_moves(label, board, moving_pieces):
    print(f"\n=== {label} ===")
    print_board(board)

    print("【moving_pieces】")
    if not moving_pieces:
        print("  （なし）")
    else:
        for mv in moving_pieces:
            print(f"  {mv['side']} {mv['kind']}  {mv['start']}→{mv['end']}  promote={mv['promote']}")


#####################################################################################
def debug_total_pieces(label, board, hands, moves_S=None, moves_N=None):
    # 盤上駒数
    board_count = sum(
        1 for r in range(9) for c in range(9)
        if board[r][c] is not None
    )
    # 持ち駒数（成り駒も含めて全部足す）
    hands_S = sum(hands["S"].values())
    hands_N = sum(hands["N"].values())
    total_hands = hands_S + hands_N

    # 移動駒数（2図ではここを足す）
    move_count = 0
    if moves_S is not None:
        move_count += len(moves_S)
    if moves_N is not None:
        move_count += len(moves_N)

    total = board_count + total_hands + move_count

    print(f"\n--- {label} ---")
    print(f"BOARD PIECES = {board_count}")
    print(f"HANDS S = {hands_S}, N = {hands_N}, TOTAL HANDS = {total_hands}")
    print(f"MOVING PIECES = {move_count}")
    print(f"TOTAL PIECES (board + hands + moves) = {total}")
    if total != 40:
        print(f"【警告】駒の総数が 40 枚ではありません: {total}")

######################################################################
def phase2_execute(board0, hands0, strategy_S, strategy_N):

    # --- 軽量デバッグ（盤＋移動駒） ---
    def debug_board_and_moves(label, board, moving_pieces):
        print(f"\n=== {label} ===")
        print("=== 盤 ===")
        print_board(board)
        print("【moving_pieces】")
        if not moving_pieces:
            print("  （なし）")
        else:
            for mv in moving_pieces:
                print(f"  {mv['side']} {mv['kind']}  {mv['start']}→{mv['end']}  promote={mv['promote']}")

    # --- 作戦から移動リスト抽出 ---
    moves_S = strategy_S["moves"]
    moves_N = strategy_N["moves"]

    # --- 2図生成（静止駒＋移動駒抽出） ---
    board2, moving_pieces = make_board2_static_only(board0, moves_S, moves_N)
    debug_board_and_moves("2図（静止駒だけ）", board2, moving_pieces)

    # --- drop戦 ---
    board1, hands1 = apply_drop_battle_phase(
        board2, hands0,
        strategy_S["drops"], strategy_N["drops"]
    )
    debug_board_and_moves("drop戦後", board1, moving_pieces)

    # --- 交差戦 ---
    board_cross, hands_cross, moving_pieces = apply_cross_battle_phase(
        board1, hands1, moving_pieces
    )
    debug_board_and_moves("交差戦後", board_cross, moving_pieces)

    # --- 迎撃戦（3引数版） ---
    board3_after_intercept, hands2, moving_pieces = apply_intercept_battle_phase(
        board_cross,      # 交差戦後の盤（3図）
        hands_cross,      # 交差戦後の持ち駒
        moving_pieces     # 移動駒リスト
    )
    debug_board_and_moves("迎撃戦後", board3_after_intercept, moving_pieces)

    # --- 4図生成 ---
    board4 = make_board4_after_intercept(board3_after_intercept)
    debug_board_and_moves("4図（迎撃戦後の静止盤）", board4, moving_pieces)

    # --- 到着地戦 ---
    board5, hands3, moving_pieces = apply_arrival_battle_phase(
        board4, hands2, moving_pieces
    )
    debug_board_and_moves("到着地戦後", board5, moving_pieces)

    # --- 最終統合 ---
    board_final, hands_final = finalize_board_and_hands_phase(board5, hands3)

    print("\n=== 最終盤 ===")
    print_board(board_final)
    print_hands(hands_final)


    ## ★ JSON を画面に表示（デバッグ用）
    #import json
    #board_json = json.dumps(board_final, ensure_ascii=False)
    #print("\n=== JSON盤 ===")
    #print(board_json)

    ## ★ JSON をファイルに保存（UI・通信で使う本命）
    #with open("board.json", "w", encoding="utf-8") as f:
    #    json.dump(board_final, f, ensure_ascii=False)


    return board_final, hands_final






############################################################################
##############################################################################
def run_match(board, hands):
    turn = 1
    while True:
        print(f"/////////////////////////////////////////////////////////////////////////")

             
        export_board_html(board, hands)



        print(f"=========== Turn {turn} ===========")
        print_board(board, title=f"Turn {turn} 開始盤")
        print_hands(hands, title=f"Turn {turn} 開始時の持ち駒")

        strategy_S = phase1_collect_strategy("S", board, hands)

        print_board(board, title=f"Turn {turn} 開始盤")
        print_hands(hands, title=f"Turn {turn} 開始時の持ち駒")


        strategy_N = phase1_collect_strategy("N", board, hands)

        ############################################################

        print("\n=== 1図 南（S）作戦図 ===")
        diagram_S = make_strategy_diagram(board, strategy_S["moves"], strategy_S["drops"])
        print_diagram(diagram_S)

        print("\n=== 1図 北（N）作戦図 ===")
        diagram_N = make_strategy_diagram(board, strategy_N["moves"], strategy_N["drops"])
        print_diagram(diagram_N)
        ####################################################################

        board, hands = phase2_execute(board, hands, strategy_S, strategy_N)

        print_board(board, title=f"Turn {turn} 終了盤")
        print_hands(hands, title=f"Turn {turn} 終了時の持ち駒")

        # 勝敗判定



        if hands["S"]["王"] > 0 and hands["N"]["王"] > 0:
            print("引き分け")
            export_board_html(board, hands)
            ans = ask_yes_no("面白かったですか？ (y/n): ")  #つけたし
            return "hikiwake"
 
        if hands["S"]["王"] > 0:
            print("南の勝ち")
            export_board_html(board, hands)
            ans = ask_yes_no("面白かったですか？ (y/n): ")  #つけたし
            return "S_win"
        if hands["N"]["王"] > 0:
            print("北の勝ち")
            export_board_html(board, hands)
            ans = ask_yes_no("面白かったですか？ (y/n): ")  #つけたし
            return "N_win"

        turn += 1

###############################
if __name__ == "__main__":
    board0 = build_initial_board_B()
    hands0 = build_initial_hands_B()
    run_match(board0, hands0)