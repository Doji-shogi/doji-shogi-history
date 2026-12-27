# 同時手番将棋　ブラウザ版（H3ルール）

ブラウザで開くだけで遊べる版です。1台の画面で、二人が交代で作戦を入れ、同時に公開します。
判定（drop戦 → 交差戦 → 迎撃戦 → 到着地戦）は、駒の動きで見られます。

遊ぶ：https://doji-shogi.github.io/doji-shogi-history/web/

パソコンで動かすときは、`index.html` と `doji_engine.js` を同じフォルダに置き、`index.html` を開いてください。

| ファイル | 内容 |
|---|---|
| index.html | 画面と操作 |
| doji_engine.js | 判定エンジン（[Python版](../engine/) を JavaScript に移したもの） |

- 判定は Python 版と比べて確かめました。73,540ターンの判定と、指せない手2万件で、結果はすべて一致しています。
- 途中の対局は、遊んだ人のブラウザの中だけに保存されます。どこにも送信しません。
- 文字の表示に Google Fonts を使います。つながらないときは、別の書体で表示されます。

ルールの詳細は [現行仕様書（H3ルール）](../spec-H3.md) を参照してください。

## ライセンス

MIT License（リポジトリ直下の [LICENSE](../LICENSE) を参照）。Copyright (c) 2026 堀内清光
