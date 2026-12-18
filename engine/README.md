# 同時手番将棋　判定エンジン（H3ルール）

同時手番将棋の1ターンの判定（drop戦 → 交差戦 → 迎撃戦 → 到着地戦 → 勝敗）を行う Python のプログラムです。
ルールの詳細は [現行仕様書（H3ルール）](../spec-H3.md) を、ルールを決めた経緯は [設計の経緯](../design-history.md) を参照してください。

## ファイル

| ファイル | 内容 |
|---|---|
| doji_engine.py | 判定エンジン本体 |
| test_doji_engine.py | 自動テスト（38件） |

## 必要なもの

Python 3（3.8 以上）。追加のライブラリは不要です。

## テストの実行方法

このフォルダで次のコマンドを実行します。

```
python3 -m unittest -v test_doji_engine
```

Windows では `python3` の代わりに `python` または `py` を使ってください。
最後に `OK` と表示されれば、すべてのテストに合格しています。

## 使い方の例

```python
from doji_engine import build_initial_board, build_initial_hands, resolve_turn

board = build_initial_board("A")    # "A" は通常の配置、"B" は歩を持ち駒にした配置
hands = build_initial_hands("A")

strategy_S = {"moves": [{"kind": "歩", "start": (7, 7), "end": (7, 6)}]}
strategy_N = {"moves": [{"kind": "歩", "start": (3, 3), "end": (3, 4)}]}

result = resolve_turn(board, hands, strategy_S, strategy_N)
print(result["result"])             # "continue" / "S_win" / "N_win" / "draw"
for e in result["events"]:
    print(e["phase"], e["text"])
```

- 座標は（筋, 段）です。南軍（S）は7〜9段目、北軍（N）は1〜3段目から始まります。
- 1ターンに「打つ」と「動かす」を合わせて3手まで指定できます。
- 規則に合わない作戦を渡すと `StrategyError` になります。
- 判定は入力の盤や持ち駒を書き換えず、新しい盤・持ち駒・結果・経過（events）を返します。

## ライセンス

MIT License（リポジトリ直下の [LICENSE](../LICENSE) を参照）。Copyright (c) 2026 堀内清光
