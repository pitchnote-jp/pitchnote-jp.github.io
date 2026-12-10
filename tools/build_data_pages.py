#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ガンバ分析室 データページ再生成スクリプト

役割:
  gamba/data/*.json を正本として、以下のデータページを再生成する。
    - gamba/schedule.html   （日程・結果）
    - gamba/standings.html  （順位・基本データ）
    - gamba/index.html      （<!--DATA-SUMMARY:START--> 〜 <!--DATA-SUMMARY:END--> の要約ブロックのみ差し替え）

運用（design-final.md 第9章 / phase1-plan.md 第5節）:
  1. 担当者が Jリーグ公式等で値を確認し、data/*.json を手作業で更新する（自動取得はしない）
  2. このスクリプトを定期ジョブ（当初は1時間に1回）で実行する
  3. 差分があれば公開側へ反映する（公開はこのスクリプトの範囲外）
  4. 「最終確認日」は data 側の last_checked をそのまま表示する。
     値を照合していないページの確認日は更新されない（確認日の意味を守る）

使い方:
  python3 tools/build_data_pages.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # site/
GAMBA = os.path.join(ROOT, "gamba")
DATA = os.path.join(GAMBA, "data")


def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


def header(club, page_title):
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page_title}｜{club['site_name']}</title>
<link rel="stylesheet" href="../assets/style.css">
</head>
<body>
<header class="site-header">
  <div class="wrap">
    <p class="site-name"><a href="index.html">{club['site_name']}</a></p>
    <p class="site-tag">ガンバ大阪の分析メディア｜ピッチノート</p>
    <p class="unofficial">非公式ファンメディアです。本サイトはクラブ公式サイトではありません。</p>
    <nav class="gnav">
      <a href="index.html">トップ</a>
      <a href="schedule.html">日程・結果</a>
      <a href="standings.html">順位・基本データ</a>
      <a href="articles.html">分析記事</a>
      <a href="players.html">選手データ</a>
      <a href="tactics.html">戦術・フォーメーション</a>
      <a href="transfers.html">移籍・編成</a>
      <a href="history.html">クラブ年表</a>
      <a href="kits.html">歴代ユニフォーム</a>
      <a href="about.html">このサイトについて</a>
    </nav>
  </div>
</header>
"""


def footer(club):
    return """
<footer class="site-footer">
  <div class="wrap">
    <div class="ad-slot">広告枠（広告審査の通過後に配信を開始します）</div>
    <div class="cols">
      <h4>他のクラブの分析室（ピッチノート）</h4>
      <ul>
        <li><a href="../index.html">ピッチノート（ハブ）へ戻る</a></li>
        <li>他クラブのサイトは準備中です。開設したクラブから順次ここに並びます。</li>
      </ul>
      <h4>このサイトについて</h4>
      <ul>
        <li><a href="about.html">運営方針・出典一覧</a></li>
        <li><a href="privacy.html">プライバシーポリシー</a></li>
      </ul>
      <p class="small">本サイトは非公式ファンメディアです。クラブ公式サイトではありません。掲載する数字には出典と最終確認日を明記しています。</p>
    </div>
    <p class="small">© ガンバ分析室（ピッチノート／非公式ファンメディア）</p>
  </div>
</footer>
</body>
</html>
"""


def source_block(sources, last_checked):
    lines = []
    for s in sources:
        lines.append(f"出典：{s['name']}（{s['url']}）")
    lines.append(f"最終確認日：{last_checked}")
    return '<div class="source-block">' + "<br>\n".join(lines) + "</div>"


def fmt_gd(gd):
    return f"+{gd}" if gd > 0 else str(gd)


def build_schedule(club, fixtures):
    ps = fixtures["played_summary"]
    rows = []
    for f in fixtures["upcoming"]:
        ko = f["kickoff"] if f.get("kickoff") else "不明"
        note = f"<br><span class=\"small\">{f['note']}</span>" if f.get("note") else ""
        rows.append(
            f"<tr><td>{f['date']}（{f['weekday']}）</td><td>{ko}</td>"
            f"<td>{f['opponent']}</td><td>{f['ha']}</td><td>{f['venue']}{note}</td></tr>"
        )
    body = f"""
<main class="wrap">
  <h1>日程・結果（{fixtures['competition']}）</h1>
  <p class="lead">ガンバ大阪の試合日程と結果のページです。今後の日程は確定分のみを載せ、結果は公式記録で照合が取れたものから追加します。</p>

  <h2>今後の試合</h2>
  <table>
    <tr><th>日付</th><th>キックオフ（日本時間）</th><th>対戦相手</th><th>ホーム／アウェイ</th><th>会場</th></tr>
    {''.join(rows)}
  </table>
  <p class="src-note">出典：Jリーグ公式サイト（確認日：{fixtures['last_checked']}）</p>

  <h2>ここまでの通算成績</h2>
  <div class="kpi-row">
    <div class="kpi"><div class="v">{ps['p']}</div><div class="k">試合</div></div>
    <div class="kpi"><div class="v">{ps['w']}</div><div class="k">勝</div></div>
    <div class="kpi"><div class="v">{ps['d']}</div><div class="k">分</div></div>
    <div class="kpi"><div class="v">{ps['l']}</div><div class="k">敗</div></div>
    <div class="kpi"><div class="v">{ps['gf']}</div><div class="k">得点</div></div>
    <div class="kpi"><div class="v">{ps['ga']}</div><div class="k">失点</div></div>
  </div>
  <p>{fixtures['results_note']}</p>
  <p>順位と前後のクラブとの差は<a href="standings.html">順位・基本データ</a>にまとめています。各試合の分析記事は<a href="articles.html">分析記事一覧</a>から読めます。</p>
  {source_block(fixtures['sources'], fixtures['last_checked'])}
</main>
"""
    return header(club, "日程・結果") + body + footer(club)


def build_standings(club, st):
    rows = []
    for r in st["excerpt"]:
        team = f"<strong>{r['team']}</strong>" if r.get("self") else r["team"]
        rows.append(
            f"<tr><td class=\"num\">{r['pos']}</td><td>{team}</td><td class=\"num\">{r['p']}</td>"
            f"<td class=\"num\">{r['w']}</td><td class=\"num\">{r['d']}</td><td class=\"num\">{r['l']}</td>"
            f"<td class=\"num\">{r['gf']}</td><td class=\"num\">{r['ga']}</td><td class=\"num\">{fmt_gd(r['gd'])}</td>"
            f"<td class=\"num\"><strong>{r['pts']}</strong></td></tr>"
        )
    sd = st["self_detail"]
    pv = st["previous_season"]
    body = f"""
<main class="wrap">
  <h1>順位・基本データ（{st['competition']}）</h1>
  <p class="lead">ガンバ大阪の現在の立ち位置を、順位の抜粋とホーム／アウェイ別の内訳で確認するページです。</p>
  <p class="small">{st['scope_note']}</p>

  <h2>順位（抜粋）</h2>
  <table>
    <tr><th class="num">順位</th><th>クラブ</th><th class="num">試合</th><th class="num">勝</th><th class="num">分</th><th class="num">敗</th><th class="num">得点</th><th class="num">失点</th><th class="num">得失点差</th><th class="num">勝ち点</th></tr>
    {''.join(rows)}
  </table>
  <p class="src-note">出典：FBref、Jリーグ公式サイト（確認日：{st['last_checked']}）</p>

  <h2>ガンバ大阪の内訳</h2>
  <table>
    <tr><th>区分</th><th class="num">試合</th><th class="num">勝</th><th class="num">分</th><th class="num">敗</th><th class="num">得点</th><th class="num">失点</th><th class="num">勝ち点</th></tr>
    <tr><td>ホーム</td><td class="num">{sd['home']['p']}</td><td class="num">{sd['home']['w']}</td><td class="num">{sd['home']['d']}</td><td class="num">{sd['home']['l']}</td><td class="num">{sd['home']['gf']}</td><td class="num">{sd['home']['ga']}</td><td class="num">{sd['home']['pts']}</td></tr>
    <tr><td>アウェイ</td><td class="num">{sd['away']['p']}</td><td class="num">{sd['away']['w']}</td><td class="num">{sd['away']['d']}</td><td class="num">{sd['away']['l']}</td><td class="num">{sd['away']['gf']}</td><td class="num">{sd['away']['ga']}</td><td class="num">{sd['away']['pts']}</td></tr>
  </table>
  <ul class="tight">
    <li>{sd['last5_text']}（FBrefの集計に基づく）</li>
    <li>チーム最多得点は{sd['top_scorer']['name']}の{sd['top_scorer']['goals']}点。正GKは{sd['main_gk']}。</li>
    <li>ホームゲームの平均観客数は{sd['avg_attendance']:,}人（FBref集計）。</li>
  </ul>
  <p class="src-note">出典：FBref（確認日：{st['last_checked']}）</p>

  <h2>参考：{pv['season']}シーズン最終成績</h2>
  <table>
    <tr><th>順位</th><th class="num">試合</th><th class="num">勝</th><th class="num">分</th><th class="num">敗</th><th class="num">得点</th><th class="num">失点</th><th class="num">得失点差</th><th class="num">勝ち点</th></tr>
    <tr><td>{pv['pos']}位</td><td class="num">{pv['p']}</td><td class="num">{pv['w']}</td><td class="num">{pv['d']}</td><td class="num">{pv['l']}</td><td class="num">{pv['gf']}</td><td class="num">{pv['ga']}</td><td class="num">{fmt_gd(pv['gd'])}</td><td class="num">{pv['pts']}</td></tr>
  </table>
  <p>{pv['season']}シーズンの優勝は{pv['champion']['team']}（勝ち点{pv['champion']['pts']}）。ガンバのチーム最多得点は{pv['top_scorer']['name']}の{pv['top_scorer']['goals']}点、平均観客数は{pv['avg_attendance']:,}人でした。</p>
  <p class="src-note">出典：FBref、Jリーグ公式サイト（確認日：{st['last_checked']}）</p>
  {source_block(st['sources'], st['last_checked'])}
</main>
"""
    return header(club, "順位・基本データ") + body + footer(club)


def summary_block(club, st, fixtures):
    self_row = next(r for r in st["excerpt"] if r.get("self"))
    nxt = fixtures["upcoming"][0] if fixtures["upcoming"] else None
    nxt_html = ""
    if nxt:
        ko = nxt["kickoff"] if nxt.get("kickoff") else "時刻不明"
        nxt_html = f"<p>次節：{nxt['date']}（{nxt['weekday']}）{ko}キックオフ、{nxt['opponent']}戦（{nxt['venue']}）。詳しくは<a href=\"schedule.html\">日程・結果</a>へ。</p>"
    return f"""<!--DATA-SUMMARY:START-->
  <div class="kpi-row">
    <div class="kpi"><div class="v">{self_row['pos']}位</div><div class="k">現在の順位（{st['competition']}）</div></div>
    <div class="kpi"><div class="v">{self_row['pts']}</div><div class="k">勝ち点（{self_row['p']}試合）</div></div>
    <div class="kpi"><div class="v">{self_row['gf']}</div><div class="k">得点</div></div>
    <div class="kpi"><div class="v">{self_row['ga']}</div><div class="k">失点</div></div>
  </div>
  {nxt_html}
  <p class="small">最終確認日：{st['last_checked']}（出典：FBref、Jリーグ公式サイト）</p>
<!--DATA-SUMMARY:END-->"""


def main():
    club = load("club.json")
    fixtures = load("fixtures.json")
    standings = load("standings.json")

    with open(os.path.join(GAMBA, "schedule.html"), "w", encoding="utf-8") as f:
        f.write(build_schedule(club, fixtures))
    print("generated: schedule.html")

    with open(os.path.join(GAMBA, "standings.html"), "w", encoding="utf-8") as f:
        f.write(build_standings(club, standings))
    print("generated: standings.html")

    index_path = os.path.join(GAMBA, "index.html")
    if os.path.exists(index_path):
        with open(index_path, encoding="utf-8") as f:
            html = f.read()
        start_marker = "<!--DATA-SUMMARY:START-->"
        end_marker = "<!--DATA-SUMMARY:END-->"
        if start_marker in html and end_marker in html:
            pre = html.split(start_marker)[0]
            post = html.split(end_marker, 1)[1]
            block = summary_block(club, standings, fixtures)
            inner = block.split(start_marker, 1)[1].rsplit(end_marker, 1)[0]
            html = pre + start_marker + inner + end_marker + post
            with open(index_path, "w", encoding="utf-8") as f:
                f.write(html)
            print("updated: index.html DATA-SUMMARY block")
        else:
            print("skip: index.html に DATA-SUMMARY マーカーがありません", file=sys.stderr)
    else:
        print("skip: index.html がまだありません（先に作成してください）", file=sys.stderr)


if __name__ == "__main__":
    main()
