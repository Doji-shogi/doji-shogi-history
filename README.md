# doji-shogi-history
Doji Shogi History

同時手番将棋の開発記録です。

## 文書

| ファイル | 内容 |
|---|---|
| [spec-H3.md](spec-H3.md) | 現行仕様書（H3ルール） |
| [design-history.md](design-history.md) | 設計の経緯（型の呼び方、複数の駒を動かす理由、G型・H型の分類） |
| 2024'9'28ゲーム学会発表資料.pdf | 2024年のゲーム学会発表資料（G3型） |
| 同時手番将棋棋譜(２３年１２月).xlsx | 2023年の人間対局の原本棋譜 |
| [engine/](engine/) | 判定エンジン（Python）とテスト |
| [demo/](demo/) | 2026年の発表で使ったデモ版（既知の不具合あり） |


## Timeline

2023
　初期版ルールによる人間対局を実施（北軍・南軍は着席位置に由来）
　Excel形式で棋譜を記録

2024
　9月28日　ゲーム学会合同研究会で発表
　このときのルールは G3型
　その後もルール改良を継続して、現在の方式へ発展

2026
　ゲーム学会合同研究会で発表
　デモ版（北軍・南軍の双方を1台のパソコンで入力する方式）を発表
　このときのルールは H3型
 
　10月　H3ルールの現行仕様書を公開
　判定エンジン（Python）を作成し、自動テストで仕様との一致を確認

## Notes

This record was created using an early version of the rules.

The rules used in 2023 (type G3) differ in some respects from the current version (type H3).

The names North Army and South Army originated from the seating positions of the players.

The original game record (Excel format) used in the 2023 human-play experiment is preserved in this repository.

## 注記

この記録は、初期バージョンのルールに基づいて作成されました。

## ライセンス

本リポジトリのプログラムは MIT ライセンスで公開しています（[LICENSE](LICENSE) を参照）。
ゲーム理論の教育・研究のために開発したもので、ダウンロード・改変・再配布は自由です。
営利目的で利用される場合は、開発者名（堀内清光）を明記していただけると幸いです。

2023年当時に適用されていたルール（G3型）は、現行のルール（H3型）とは一部異なります。

「北軍（North Army）」および「南軍（South Army）」という名称は、プレイヤーの着席位置に由来しています。

2023年の人間対局実験で用いた原本棋譜（Excel形式）を保存しています。
