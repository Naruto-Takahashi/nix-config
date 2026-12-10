# 作業の手順、確認、Artifact の制約、落とし穴

## 作り方(ビルド)

1. `assets/` を作業用にコピー(例: スクラッチパッド `…/scratchpad/site/`)。**リポジトリには入れない**。確定した文書ではなく、派生物のため。
   ただし、スクラッチパッドは再起動で消える。長く使うなら、別の非公開リポジトリか、外部脳に置くことを、ユーザーに提案する。
2. `skeleton.html` 先頭の `GROUPS`/`PAGES` を編集。ページの順番が、前後リンクの順。`s` を付けると、メニューに小分類が出る。
3. `pages/<id>.html` に `<section data-page="<id>">…</section>`。冒頭は `<h1>`、`<p class="lead">`、`<p class="src">`(根拠と確認日)。
4. `build.py` の `ORDER` を編集して `python3 build.py`。`index.html` が1枚できる。
5. ページを足したら、`PAGES` と `ORDER` の両方に足す(片方だと、メニューだけ・本文だけが出る)。

JS が自動でやること: ルーティング(`#id`)、メニュー、目次カード、パンくず、前後リンク、目次ブロックと大見出しの番号(見出し3つ以上)、先頭へ戻るボタン。
ページの HTML にこれらを手で書かない(パンくずの `<p class="crumb">` は書かなくてよい)。

## 確認(必ず画面で)

ヘッドレス Chrome で、スクリーンショットを撮って見る。Playwright のキャッシュに入っている `chrome-headless-shell` が使える:

```bash
B=$(find ~/Library/Caches/ms-playwright/chromium_headless_shell-* -type f -name chrome-headless-shell | head -1)
"$B" --no-sandbox --hide-scrollbars --window-size=1360,2000 --virtual-time-budget=4000 \
  --screenshot=/path/shot.png "file://$PWD/index.html#page-id"
```

- 長いページは、`--window-size=1360,3000` のように、高さを増やす。切り出しは `sips -c <高さ> <幅> --cropOffset <上> <左> in.png --out out.png`。
- 見る順: ①目次ページ ②図のあるページ(文字の大きさ・重なり) ③表の多いページ ④見出し3つ以上と2以下のページ(番号の有無) ⑤スマホ幅(`--window-size=390,1600`) ⑥ダークテーマ。
- 外部サイトの見た目を調べるときも、同じ方法で、実際の画面を撮る(CSS を読むだけでは雰囲気が分からない)。
- 変更を公開する前に、撮り直す。**自分の見ていない版を公開しない**。

## Artifact として出すときの制約

- 1枚の HTML(`index.html`)。外部のスクリプトは使わない。スタイルシートは Google Fonts だけ。
- ハッシュは `#id` の形だけ(`#a/b`、`#a?x` は使えない)。目次のリンクは、`preventDefault` して `scrollIntoView` で動かす(ハッシュを変えない)。
- `<title>` は2〜4語の名前。`:root` にトークン、ダークは `prefers-color-scheme` と `[data-theme]` の両方、`body` の背景は明示。
- 公開範囲は、ユーザーが Share メニューで決める(こちらからは変えられない)。公開しても「非公開」とは言い切らない。
- 更新は同じパスで再公開(URLが保たれる)。版が上がる。

## 踏んだ不具合(再発しやすい)

| 症状 | 原因 | 対処 |
|---|---|---|
| 図の文字が小さくて読めない | viewBox の幅が1000超で、本文幅に縮む | W を1000以下に描き直す。文字クラスのサイズを上げる |
| 円筒(DB)が、上の楕円が円になって崩れた | CSS `.box{rx:6px}` が ellipse にも効いた | `rect.box` にだけ指定 |
| 手順(`ol.seq`)が1文字幅に潰れた | `li` を `display:grid` にし、子要素(b・テキスト・code)が別々のセルになった | `li` は `display:block`、番号は `::before` を絶対配置 |
| ラベルが線と重なった | ラベルを線と同じ高さに置いた | 線の上へ(y を小さく) |
| 流れ(`.flow`)の最後の矢印が行末に取り残された | 箱が折り返した | 箱の `flex-basis` を小さく(112px)、箱は5つまで |
| 小見出し用の縦線がメニューの見出しにも付いた | `h3` に直接スタイルした | `.grp h3` を別に上書き |
| 黄色いマーカーが多すぎた | 太字すべてに黄色を引いた | 灰を基本、黄色は `<mark>` の明示だけ |
| 色のスタイルを足し続けて CSS が層になった | 指摘のたびに末尾へ上書きを追記した | 最終形は `assets/site.css` に整理済み。ここから始め、追記でなく**書き換え**で直す |

## 環境のくせ(macOS・このユーザー)

- `ls` は `eza` の別名で、`ls path` が失敗することがある(`command ls` を使う)。
- BSD の `sed -i` は、`-i ''` が要る。複雑な置換は、Python で書く。
- `cp` の対話確認で止まることがある(`command cp -f`)。`cp x /dev/null` のようなことをしない。
- 画面の確認や外部サイトの取得でも、秘密(APIキー・鍵)を貼らない。
