# 更新の仕組みメモ（update-notes）

作成日：2026-12-05
対象：ピッチノート／ガンバ分析室（フェーズ1パイロット）
根拠：design-final.md 第9章（更新運用）、phase1-plan.md 第5節（1時間更新の対象ページと運用手順）

---

## 1. データの持ち方（分離構造）

公開ページのうち「時事データ」を持つ部分は、HTMLに直接書かず、JSONを正本として分離している。

| データファイル | 内容 | 主な反映先 |
|---|---|---|
| `gamba/data/club.json` | クラブ基本情報（サイト名、監督、最終確認日） | 全データページのヘッダ情報 |
| `gamba/data/fixtures.json` | 今後の日程、通算成績サマリー、結果掲載の方針 | `schedule.html`、トップの要約 |
| `gamba/data/standings.json` | 順位抜粋、自クラブの内訳（ホーム／アウェイ、直近5試合）、前季成績 | `standings.html`、トップの要約 |
| `gamba/data/players.json` | 選手データページの収録内容 | `players.html`（現状は手書きHTMLと内容を一致させて管理。次回更新時に生成対象へ移行予定） |

記事ページ・年表・歴代ユニフォーム・戦術・移籍ページは1時間更新の対象外（週次〜節単位の手作業更新）。

## 2. 再生成の手順

前提：担当者が **Jリーグ公式サイト等で値を目視確認し、JSONを手作業で更新した後** に行う。自動取得（スクレイピング）はしない。

```bash
cd site/
python3 tools/build_data_pages.py
```

スクリプトの動作：
1. `gamba/schedule.html` を fixtures.json から再生成
2. `gamba/standings.html` を standings.json から再生成
3. `gamba/index.html` の `<!--DATA-SUMMARY:START-->`〜`<!--DATA-SUMMARY:END-->` の間だけを、順位・次節情報で差し替え（記事一覧などの手書き部分は保持される）

定期ジョブへの組み込み（公開フェーズで実施）：
- cronで1時間に1回、上記スクリプトを実行する
- 実行前後で対象ファイルの差分を確認し、差分がある場合のみ公開側（GitHub Pages）へ反映する。差分がなければスキップ
- 「最終確認日」はJSONの `last_checked` をそのまま表示する。値を照合していないページの確認日は更新しない（確認日の意味を守るため、スクリプトは日付を自動で進めない）

## 3. 値の確認手順（担当者作業）

1. 試合終了後・日程変更の発表時に、Jリーグ公式サイトで結果・日時を確認する
2. 確認した値だけをJSONに反映し、`last_checked` を当日に更新する
3. 再生成スクリプトを実行し、表示を確認する
4. 情報源側に不整合がある・確認が取れない場合は、前回値を維持し `last_checked` も据え置く（誤った値を出すより、古い値＋古い確認日を優先する）

## 4. 間隔を狭める条件（将来）

- フェーズ1の間は1時間で固定する
- 広告収入の実測が出た段階で、収益が出ているリーグ・試合日周辺から段階的に狭める（30分→15分→試合中のみ高頻度）
- 判断材料：習慣ページのPV、試合日のアクセス集中の有無、更新コスト

## 5. 現在のデータ状態（2026-12-05時点）

- 順位・成績：FBrefの2026-27 J1集計（16〜17試合時点）で照合。出典と確認日は各ページに表示済み
- 今後の日程：2026-12-16 柏レイソル戦（19:00）、2026-12-19 FC町田ゼルビア戦（時刻未確認）を掲載
- 試合別の過去結果：公式記録で照合が取れたものから順次追加する運用とし、現時点では未掲載（未確認の結果を置かない）

---

## 6. 百科事典方式の運用手順（2026-12-05 百科事典化で追加）

公開ページは原則としてすべて `data/*.json`（正データ）から `tools/build_site.py` で生成する。
HTMLを直接編集しない。手順は「データ追加・修正 → ビルド → 検証」の3ステップで固定する。

### 6.1 データの追加・修正

| データファイル | 内容 | 主な反映先 |
|---|---|---|
| `data/roster-all.json` | 歴代選手335名（詳細92名＋基本情報243名） | `history-players.html`、シーズン個別ページの在籍選手、検索インデックス |
| `data/matches-registry.json` | 公式戦レジストリ325試合（大会別・年度別の収録率つき） | シーズン個別ページの試合一覧、`matches.html`、検索インデックス |
| `data/history-seasons.json` | 全48シーズンの成績 | `season-{season_id}.html` ×48、`history-seasons.html` |
| `data/rivals.json` / `academy.json` / `management.json` / `supporters.json` / `news-timeline.json` | ライバル、アカデミー、経営、サポーター文化、公式発表年表 | 同名のカテゴリーページ |
| 既存の history-*.json / squad.json / fixtures.json 等 | 従来どおり | 従来ページ＋相互リンクの生成元 |

- 未確認の項目は `null` のままにする（ページでは「未確認」と表示される）。推測で埋めない。
- 値は出典で照合したときだけ更新し、そのレコードの `last_checked` を当日に進める。
  照合していない更新では `last_checked` を進めない。
- 相互リンク（シーズン⇔選手、シーズン⇔試合など）はデータに手書きしない。
  生成時にID・年度から逆引きして自動生成される（`build_indexes`）。
- 全ページのフッターには、データファイル全体の `last_checked` の最大値が
  「掲載データの最終確認日」として自動表示される。

### 6.2 ビルドと検証

```bash
cd ~/workspace/jleague-network
PITCHNOTE_BASE_URL=https://pitchnote-jp.github.io python3 tools/build_site.py
python3 tools/validate_site.py   # 「ALL CHECKS PASSED」になるまで修正する
```

- 生成は決定的（同じ入力からは同じ出力）。日時依存の値は埋め込まない。
- 検証内容：内部リンク全数、選手・試合・記事ページの生成漏れ、必須要素
  （title/description/canonical/JSON-LD/非公式表記）、シーズンページ48件の存在と
  `history-seasons.html` からのリンク、`history-players.html` の収録数＝
  `roster-all.json` の選手数、新規カテゴリーページの存在、
  `gamba/search-index.json` の妥当性・件数・URL実在、`matches.html` の存在。
- 検索インデックス（`site/gamba/search-index.json`）も生成物。手で編集しない。
- 既存URLは変更禁止。新ページは新URLでのみ追加する。
