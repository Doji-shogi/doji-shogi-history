"""doji_engine.py の自己テスト。  python3 -m unittest -v test_doji_engine"""
import copy
import json
import unittest

from doji_engine import (
    StrategyError,
    build_initial_board,
    build_initial_hands,
    count_pieces,
    empty_board,
    empty_hands,
    get_piece,
    make_piece,
    resolve_turn,
    set_piece,
)


def mk(pieces, hands_S=None, hands_N=None):
    """pieces: [(kind, owner, file, rank), ...]"""
    board = empty_board()
    for kind, owner, f, r in pieces:
        set_piece(board, (f, r), make_piece(kind, owner, (f, r)))
    hands = empty_hands()
    for k, v in (hands_S or {}).items():
        hands["S"][k] = v
    for k, v in (hands_N or {}).items():
        hands["N"][k] = v
    return board, hands


def at(board, f, r):
    return get_piece(board, (f, r))


def mv(kind, start, end, promote=False):
    return {"kind": kind, "start": start, "end": end, "promote": promote}


def dr(kind, pos):
    return {"kind": kind, "pos": pos}


def board_count(board):
    return sum(1 for row in board for p in row if p is not None)


class TestDropBattle(unittest.TestCase):
    def test_same_square_exchange(self):
        board, hands = mk([], {"歩": 1}, {"金": 1})
        res = resolve_turn(board, hands, {"drops": [dr("歩", (5, 5))]}, {"drops": [dr("金", (5, 5))]})
        self.assertIsNone(at(res["board"], 5, 5))
        self.assertEqual((res["hands"]["S"]["歩"], res["hands"]["S"]["金"]), (0, 1))
        self.assertEqual((res["hands"]["N"]["歩"], res["hands"]["N"]["金"]), (1, 0))

    def test_different_squares_both_placed(self):
        board, hands = mk([], {"歩": 1}, {"金": 1})
        res = resolve_turn(board, hands, {"drops": [dr("歩", (5, 5))]}, {"drops": [dr("金", (4, 4))]})
        self.assertEqual((at(res["board"], 5, 5)["owner"], at(res["board"], 5, 5)["kind"]), ("S", "歩"))
        self.assertEqual((at(res["board"], 4, 4)["owner"], at(res["board"], 4, 4)["kind"]), ("N", "金"))
        self.assertEqual(at(res["board"], 5, 5)["state"], "静止")


class TestCross(unittest.TestCase):
    def test_swap_exchange(self):
        board, hands = mk([("角", "S", 5, 5), ("角", "N", 3, 3)])
        res = resolve_turn(board, hands,
                           {"moves": [mv("角", (5, 5), (3, 3))]},
                           {"moves": [mv("角", (3, 3), (5, 5))]})
        self.assertEqual(board_count(res["board"]), 0)
        self.assertEqual(res["hands"]["S"]["角"], 1)
        self.assertEqual(res["hands"]["N"]["角"], 1)

    def test_pass_through(self):
        board, hands = mk([("飛", "S", 1, 5), ("飛", "N", 9, 5)])
        res = resolve_turn(board, hands,
                           {"moves": [mv("飛", (1, 5), (8, 5))]},
                           {"moves": [mv("飛", (9, 5), (2, 5))]})
        self.assertEqual(at(res["board"], 8, 5)["owner"], "S")
        self.assertEqual(at(res["board"], 2, 5)["owner"], "N")
        self.assertEqual(sum(res["hands"]["S"].values()) + sum(res["hands"]["N"].values()), 0)


class TestIntercept(unittest.TestCase):
    def test_drop_intercepts_multiple_long_range(self):
        board, hands = mk([("飛", "S", 1, 5), ("香", "S", 4, 9)], hands_N={"歩": 1})
        res = resolve_turn(board, hands,
                           {"moves": [mv("飛", (1, 5), (8, 5)), mv("香", (4, 9), (4, 2))]},
                           {"drops": [dr("歩", (4, 5))]})
        self.assertEqual(res["hands"]["N"]["飛"], 1)
        self.assertEqual(res["hands"]["N"]["香"], 1)
        self.assertEqual(board_count(res["board"]), 1)
        stay = at(res["board"], 4, 5)
        self.assertEqual((stay["owner"], stay["kind"]), ("N", "歩"))
        self.assertTrue(any(e["phase"] == "intercept" for e in res["events"]))

    def test_no_intercept_at_destination(self):
        board, hands = mk([("飛", "S", 1, 5)], hands_N={"歩": 1})
        res = resolve_turn(board, hands,
                           {"moves": [mv("飛", (1, 5), (4, 5))]},
                           {"drops": [dr("歩", (4, 5))]})
        piece = at(res["board"], 4, 5)
        self.assertEqual((piece["owner"], piece["kind"]), ("S", "飛"))
        self.assertEqual(res["hands"]["S"]["歩"], 1)
        self.assertEqual(res["hands"]["N"]["飛"], 0)


class TestArrival(unittest.TestCase):
    def test_mover_beats_static(self):
        board, hands = mk([("金", "S", 5, 5), ("歩", "N", 5, 4)])
        res = resolve_turn(board, hands, {"moves": [mv("金", (5, 5), (5, 4))]}, {})
        self.assertEqual(at(res["board"], 5, 4)["owner"], "S")
        self.assertEqual(res["hands"]["S"]["歩"], 1)

    def test_mover_vs_mover_exchange(self):
        board, hands = mk([("金", "S", 5, 6), ("金", "N", 5, 4)])
        res = resolve_turn(board, hands,
                           {"moves": [mv("金", (5, 6), (5, 5))]},
                           {"moves": [mv("金", (5, 4), (5, 5))]})
        self.assertEqual(board_count(res["board"]), 0)
        self.assertEqual(res["hands"]["S"]["金"], 1)
        self.assertEqual(res["hands"]["N"]["金"], 1)

    def test_promotion_and_captured_promoted_piece_reverts(self):
        board, hands = mk([("歩", "S", 5, 4), ("銀", "N", 5, 3), ("金", "N", 5, 2)])
        res1 = resolve_turn(board, hands, {"moves": [mv("歩", (5, 4), (5, 3), True)]}, {})
        self.assertEqual(at(res1["board"], 5, 3)["kind"], "と")
        self.assertEqual(res1["hands"]["S"]["銀"], 1)
        res2 = resolve_turn(res1["board"], res1["hands"], {}, {"moves": [mv("金", (5, 2), (5, 3))]})
        self.assertEqual(at(res2["board"], 5, 3)["kind"], "金")
        self.assertEqual(res2["hands"]["N"]["歩"], 1)   # と → 歩 に戻る
        self.assertEqual(res2["hands"]["N"]["と"] if "と" in res2["hands"]["N"] else 0, 0)


class TestWinLoss(unittest.TestCase):
    def setUp(self):
        self.board, self.hands = mk([
            ("王", "S", 5, 9), ("王", "N", 5, 1), ("飛", "S", 9, 1), ("飛", "N", 1, 9),
        ])

    def test_south_wins(self):
        res = resolve_turn(self.board, self.hands, {"moves": [mv("飛", (9, 1), (5, 1))]}, {})
        self.assertEqual(res["result"], "S_win")
        self.assertEqual(res["hands"]["S"]["王"], 1)

    def test_north_wins(self):
        res = resolve_turn(self.board, self.hands, {}, {"moves": [mv("飛", (1, 9), (5, 9))]})
        self.assertEqual(res["result"], "N_win")

    def test_draw_when_both_kings_taken(self):
        res = resolve_turn(self.board, self.hands,
                           {"moves": [mv("飛", (9, 1), (5, 1))]},
                           {"moves": [mv("飛", (1, 9), (5, 9))]})
        self.assertEqual(res["result"], "draw")

    def test_continue(self):
        res = resolve_turn(self.board, self.hands, {}, {})
        self.assertEqual(res["result"], "continue")


class TestMoveOrder(unittest.TestCase):
    def test_vacated_square_reusable_regardless_of_input_order(self):
        # 王が先に動くので、その後に金が元の位置へ進める（入力順は問わない）
        board, hands = mk([("王", "S", 5, 5), ("金", "S", 5, 6)])
        res = resolve_turn(board, hands,
                           {"moves": [mv("金", (5, 6), (5, 5)), mv("王", (5, 5), (5, 4))]}, {})
        self.assertEqual(at(res["board"], 5, 4)["kind"], "王")
        self.assertEqual(at(res["board"], 5, 5)["kind"], "金")

    def test_lower_priority_first_is_rejected(self):
        # 金が動いたあとに王を元の位置へ戻すことはできない
        board, hands = mk([("王", "S", 5, 6), ("金", "S", 5, 5)])
        with self.assertRaises(StrategyError):
            resolve_turn(board, hands,
                         {"moves": [mv("金", (5, 5), (5, 4)), mv("王", (5, 6), (5, 5))]}, {})

    def test_same_piece_twice_rejected(self):
        board, hands = mk([("歩", "S", 5, 6)])
        with self.assertRaises(StrategyError):
            resolve_turn(board, hands,
                         {"moves": [mv("歩", (5, 6), (5, 5)), mv("歩", (5, 5), (5, 4))]}, {})


class TestValidation(unittest.TestCase):
    def check_rejected(self, board, hands, strat_S=None, strat_N=None):
        with self.assertRaises(StrategyError):
            resolve_turn(board, hands, strat_S or {}, strat_N or {})

    def test_own_multiple_arrival(self):
        board, hands = mk([("金", "S", 4, 6), ("金", "S", 6, 6)])
        self.check_rejected(board, hands, {"moves": [mv("金", (4, 6), (5, 5)), mv("金", (6, 6), (5, 5))]})

    def test_cannot_land_on_own_static(self):
        board, hands = mk([("金", "S", 5, 5), ("歩", "S", 5, 4)])
        self.check_rejected(board, hands, {"moves": [mv("金", (5, 5), (5, 4))]})

    def test_cannot_pass_through_own_piece(self):
        board, hands = mk([("飛", "S", 1, 5), ("歩", "S", 4, 5)])
        self.check_rejected(board, hands, {"moves": [mv("飛", (1, 5), (8, 5))]})

    def test_cannot_pass_through_enemy_piece(self):
        board, hands = mk([("飛", "S", 1, 5), ("歩", "N", 4, 5)])
        self.check_rejected(board, hands, {"moves": [mv("飛", (1, 5), (8, 5))]})

    def test_knight_jumps_over_pieces(self):
        board, hands = mk([("桂", "S", 5, 5), ("歩", "S", 5, 4)])
        res = resolve_turn(board, hands, {"moves": [mv("桂", (5, 5), (4, 3))]}, {})
        self.assertEqual(at(res["board"], 4, 3)["kind"], "桂")

    def test_more_than_three_actions(self):
        board, hands = mk([("王", "S", 5, 9)], {"金": 3})
        self.check_rejected(board, hands, {
            "drops": [dr("金", (1, 5)), dr("金", (2, 5)), dr("金", (3, 5))],
            "moves": [mv("王", (5, 9), (5, 8))],
        })

    def test_three_actions_ok(self):
        board, hands = mk([("王", "S", 5, 9)], {"金": 2})
        res = resolve_turn(board, hands, {
            "drops": [dr("金", (1, 5)), dr("金", (2, 5))],
            "moves": [mv("王", (5, 9), (5, 8))],
        }, {})
        self.assertEqual(board_count(res["board"]), 3)

    def test_drop_on_occupied(self):
        board, hands = mk([("歩", "N", 5, 5)], {"金": 1})
        self.check_rejected(board, hands, {"drops": [dr("金", (5, 5))]})

    def test_nifu(self):
        board, hands = mk([("歩", "S", 5, 5)], {"歩": 1})
        self.check_rejected(board, hands, {"drops": [dr("歩", (5, 3))]})

    def test_promoted_pawn_is_not_nifu(self):
        board, hands = mk([("と", "S", 5, 5)], {"歩": 1})
        res = resolve_turn(board, hands, {"drops": [dr("歩", (5, 3))]}, {})
        self.assertEqual(at(res["board"], 5, 3)["kind"], "歩")

    def test_drop_on_dead_rank(self):
        board, hands = mk([], {"歩": 1, "香": 1, "桂": 1}, {"歩": 1, "桂": 1})
        # 南は1段目（歩・香）、1〜2段目（桂）に打てない
        self.check_rejected(board, hands, {"drops": [dr("歩", (5, 1))]})
        self.check_rejected(board, hands, {"drops": [dr("香", (5, 1))]})
        self.check_rejected(board, hands, {"drops": [dr("桂", (5, 1))]})
        self.check_rejected(board, hands, {"drops": [dr("桂", (5, 2))]})
        # 北は9段目（歩・香）、8〜9段目（桂）に打てない
        self.check_rejected(board, hands, strat_N={"drops": [dr("歩", (5, 9))]})
        self.check_rejected(board, hands, strat_N={"drops": [dr("桂", (5, 8))]})
        # 打てる段
        res = resolve_turn(board, hands, {"drops": [dr("桂", (5, 3)), dr("歩", (4, 2))]}, {"drops": [dr("桂", (5, 7))]})
        self.assertEqual(at(res["board"], 5, 3)["kind"], "桂")
        self.assertEqual(at(res["board"], 4, 2)["kind"], "歩")
        self.assertEqual(at(res["board"], 5, 7)["owner"], "N")

    def test_drop_without_hand_piece(self):
        board, hands = mk([])
        self.check_rejected(board, hands, {"drops": [dr("金", (5, 5))]})

    def test_illegal_shape(self):
        board, hands = mk([("歩", "S", 5, 5)])
        self.check_rejected(board, hands, {"moves": [mv("歩", (5, 5), (5, 3))]})

    def test_forced_promotion(self):
        board, hands = mk([("歩", "S", 5, 2)])
        self.check_rejected(board, hands, {"moves": [mv("歩", (5, 2), (5, 1), False)]})
        res = resolve_turn(board, hands, {"moves": [mv("歩", (5, 2), (5, 1), True)]}, {})
        self.assertEqual(at(res["board"], 5, 1)["kind"], "と")

    def test_cannot_promote_outside_zone(self):
        board, hands = mk([("歩", "S", 5, 6)])
        self.check_rejected(board, hands, {"moves": [mv("歩", (5, 6), (5, 5), True)]})

    def test_wrong_owner_piece(self):
        board, hands = mk([("歩", "N", 5, 5)])
        self.check_rejected(board, hands, {"moves": [mv("歩", (5, 5), (5, 4))]})


class TestWholeGame(unittest.TestCase):
    def test_initial_position_A(self):
        board, hands = build_initial_board("A"), build_initial_hands("A")
        self.assertEqual(count_pieces(board, hands), 40)
        self.assertEqual((at(board, 2, 8)["owner"], at(board, 2, 8)["kind"]), ("S", "飛"))
        self.assertEqual((at(board, 8, 8)["owner"], at(board, 8, 8)["kind"]), ("S", "角"))
        self.assertEqual((at(board, 8, 2)["owner"], at(board, 8, 2)["kind"]), ("N", "飛"))

    def test_initial_position_B(self):
        board, hands = build_initial_board("B"), build_initial_hands("B")
        self.assertEqual(count_pieces(board, hands), 40)
        self.assertEqual(hands["S"]["歩"], 9)

    def test_first_turn_A_keeps_40_pieces(self):
        board, hands = build_initial_board("A"), build_initial_hands("A")
        res = resolve_turn(board, hands,
                           {"moves": [mv("歩", (5, 7), (5, 6))]},
                           {"moves": [mv("歩", (5, 3), (5, 4))]})
        self.assertEqual(count_pieces(res["board"], res["hands"]), 40)
        self.assertEqual(res["result"], "continue")

    def test_turn_B_with_drops_keeps_40_pieces(self):
        board, hands = build_initial_board("B"), build_initial_hands("B")
        res = resolve_turn(board, hands, {"drops": [dr("歩", (5, 5))]}, {"drops": [dr("歩", (5, 5))]})
        self.assertEqual(count_pieces(res["board"], res["hands"]), 40)
        self.assertEqual(res["hands"]["S"]["歩"], 9)

    def test_inputs_not_mutated(self):
        board, hands = build_initial_board("B"), build_initial_hands("B")
        b0, h0 = copy.deepcopy(board), copy.deepcopy(hands)
        resolve_turn(board, hands, {"drops": [dr("歩", (5, 5))]}, {"drops": [dr("歩", (4, 4))]})
        self.assertEqual(board, b0)
        self.assertEqual(hands, h0)

    def test_json_style_input(self):
        """サーバー経由（JSON）では座標がリストになる。"""
        board, hands = build_initial_board("A"), build_initial_hands("A")
        s = json.loads('{"moves":[{"kind":"歩","start":[5,7],"end":[5,6],"promote":false}]}')
        res = resolve_turn(board, hands, s, {})
        self.assertEqual(at(res["board"], 5, 6)["kind"], "歩")
        json.dumps(res["board"], ensure_ascii=False)   # 結果もそのままJSON化できる
        json.dumps(res["hands"], ensure_ascii=False)


if __name__ == "__main__":
    unittest.main()