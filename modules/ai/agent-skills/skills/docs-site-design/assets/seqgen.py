"""シーケンス図・関門図の生成。参加者の並びと、メッセージの一覧から、サイトの図と同じクラスのSVGを作る。
使い方: 末尾の SEQS に、seq() / gates() の結果を入れる。下の定義は中立な例なので、書き換えて使う。
色クラス(b-b・b-g など)の意味は、文書ごとに決めて、図の凡例か本文で示す。"""
import html

W = 1000
ROW = 46


def est(s):
    return sum(15 if ord(c) > 0x2e80 else 8.2 for c in s)


def seq(sid, title, parts, steps):
    n = len(parts)
    m = 20
    sp = (W - 2 * m) / n
    xs = [m + sp * (i + .5) for i in range(n)]
    idx = {p[0]: i for i, p in enumerate(parts)}
    bw = min(190, sp - 24)
    out = []
    y = 78 if steps[0][0] == "phase" else 100
    body = []
    for st in steps:
        k = st[0]
        if k == "phase":
            y += 14
            body.append(f'<text class="phase" x="{m}" y="{y}">{html.escape(st[1])}</text>')
            y += 34
        elif k == "msg":
            _, a, b, label, *opt = st
            kind = opt[0] if opt else ""
            xa, xb = xs[idx[a]], xs[idx[b]]
            d = 1 if xb > xa else -1
            x1, x2 = xa + 6 * d, xb - 6 * d
            cls = "edge" + (" ret" if kind in ("ret", "fail") else "")
            style = ' stroke="var(--red-s)"' if kind == "fail" else ""
            mk = "ar-r" if kind == "fail" else "ar"
            body.append(f'<path class="{cls}"{style} d="M{x1:.0f} {y} H{x2:.0f}" marker-end="url(#{mk})"/>')
            cx = (xa + xb) / 2
            if est(label) > abs(xb - xa) - 14:
                print(f"  [warn] {sid}: ラベルが長い({est(label):.0f}>{abs(xb-xa)-14:.0f}): {label}")
            body.append(f'<text class="msg-l" x="{cx:.0f}" y="{y-9}" text-anchor="middle">{html.escape(label)}</text>')
            y += ROW
        elif k == "self":
            _, a, label = st
            xa = xs[idx[a]]
            body.append(f'<path class="edge" d="M{xa+6:.0f} {y-14} h34 v28 h-34" marker-end="url(#ar)"/>')
            body.append(f'<text class="msg-l" x="{xa+50:.0f}" y="{y+4}">{html.escape(label)}</text>')
            y += ROW + 4
        elif k == "note":
            _, a, b, label = st
            xa, xb = xs[idx[a]], xs[idx[b]]
            x1, x2 = min(xa, xb) - 40, max(xa, xb) + 40
            body.append(f'<rect class="box b-k" x="{x1:.0f}" y="{y-20}" width="{x2-x1:.0f}" height="32" rx="8"/>')
            body.append(f'<text class="t-s" x="{(x1+x2)/2:.0f}" y="{y+1}" text-anchor="middle">{html.escape(label)}</text>')
            y += ROW
    H = y + 6
    out.append(f'<svg viewBox="0 0 {W} {H}" width="{W}" role="img" aria-labelledby="{sid}-t"><title id="{sid}-t">{html.escape(title)}</title>')
    for i, (name, cls, sub) in enumerate(parts):
        x = xs[i]
        out.append(f'<path class="life" d="M{x:.0f} 60 V{H-2}"/>')
        out.append(f'<rect class="box {cls}" x="{x-bw/2:.0f}" y="6" width="{bw:.0f}" height="52" rx="12"/>')
        out.append(f'<text class="t t-h" x="{x:.0f}" y="28" text-anchor="middle">{html.escape(name)}</text>')
        out.append(f'<text class="t-s" x="{x:.0f}" y="48" text-anchor="middle">{html.escape(sub)}</text>')
    out += body
    out.append("</svg>")
    return '<div class="panel svgwrap seqwrap">' + "\n".join(out) + "</div>"



def gates(sid, title, start, gate_list, final, final_cls="b-r", gate_x=30, gate_w=470, exit_x=640, exit_w=330):
    """縦に並んだ関門。全部「はい」なら最後へ進み、1つでも「いいえ」なら、右の出口へ抜ける。
    gate_list: (問い, 「いいえ」の行き先, 出口の色クラス)"""
    pitch = 74
    h0 = 46
    y = 12
    o = []
    cx = gate_x + gate_w / 2
    o.append(f'<rect class="box b-b" x="{gate_x}" y="{y}" width="{gate_w}" height="{h0}" rx="12"/><text class="t t-h" x="{cx:.0f}" y="{y+29}" text-anchor="middle">{html.escape(start)}</text>')
    y += h0
    for q, no, ncls in gate_list:
        o.append(f'<path class="edge" d="M{cx:.0f} {y} V{y+pitch-h0} " marker-end="url(#ar)"/>')
        o.append(f'<text class="edge-l" x="{cx+10:.0f}" y="{y+(pitch-h0)/2+5}">はい</text>')
        y += pitch - h0
        o.append(f'<rect class="box b-q" x="{gate_x}" y="{y}" width="{gate_w}" height="{h0}" rx="12"/><text class="t" x="{cx:.0f}" y="{y+29}" text-anchor="middle">{html.escape(q)}</text>')
        ym = y + h0 / 2
        o.append(f'<path class="edge" d="M{gate_x+gate_w} {ym} H{exit_x}" marker-end="url(#ar)"/><text class="edge-l" x="{(gate_x+gate_w+exit_x)/2:.0f}" y="{ym-8}" text-anchor="middle">いいえ</text>')
        o.append(f'<rect class="box {ncls}" x="{exit_x}" y="{y}" width="{exit_w}" height="{h0}" rx="12"/><text class="t" x="{exit_x+exit_w/2:.0f}" y="{y+29}" text-anchor="middle">{html.escape(no)}</text>')
        if est(q) > gate_w - 20 or est(no) > exit_w - 20:
            print(f"  [warn] {sid}: 長い: {q} / {no}")
        y += h0
    o.append(f'<path class="edge" d="M{cx:.0f} {y} V{y+pitch-h0}" marker-end="url(#ar)"/><text class="edge-l" x="{cx+10:.0f}" y="{y+(pitch-h0)/2+5}">はい</text>')
    y += pitch - h0
    o.append(f'<rect class="box {final_cls}" x="{gate_x}" y="{y}" width="{gate_w}" height="{h0+4}" rx="12"/><text class="t t-h" x="{cx:.0f}" y="{y+31}" text-anchor="middle">{html.escape(final)}</text>')
    H = y + h0 + 16
    return (f'<div class="panel svgwrap"><svg viewBox="0 0 1000 {H}" width="1000" role="img" aria-labelledby="{sid}-t"><title id="{sid}-t">{html.escape(title)}</title>'
            + "".join(o) + "</svg></div>")


SEQS = {}

# 例1: シーケンス図。parts=(名前, 色クラス, 補足)、steps=("msg", 送り元, 宛先, 文, 種別) など。
# 種別: 省略=呼び出し / "ret"=戻り / "fail"=失敗(点線)。("phase", 見出し) で区切り、("self", 名前, 文) で自己処理。
SEQS["example-seq"] = seq("sq-example", "サインインの流れ。確認に成功すれば続行し、失敗すれば拒否する", [
    ("利用者", "b-g", "ブラウザ"),
    ("アプリ", "b-b", "サービスA"),
    ("認証基盤", "b-g", "外部"),
    ("データベース", "b-p", "セッション"),
], [
    ("phase", "サインインを始める"),
    ("msg", "利用者", "アプリ", "サインインを押す"),
    ("msg", "アプリ", "利用者", "認証基盤へ案内する", "ret"),
    ("msg", "利用者", "認証基盤", "認証して、同意する"),
    ("msg", "認証基盤", "利用者", "確認用のコードを付けて戻す", "ret"),
    ("phase", "確かめて、許可する"),
    ("msg", "利用者", "アプリ", "コードを渡す"),
    ("self", "アプリ", "コードの有効性を確かめる"),
    ("msg", "アプリ", "データベース", "セッションを保存する"),
    ("msg", "アプリ", "利用者", "セッションを渡す", "ret"),
    ("msg", "アプリ", "利用者", "確認に失敗したら、渡さない", "fail"),
])


# 例2: 関門図。全部「はい」なら最後へ進み、1つでも「いいえ」なら右の出口へ抜ける。
SEQS["example-gates"] = gates("gt-example", "削除の判定。すべての条件を満たした対象だけを削除する", "一定間隔で、対象の一覧を取る", [
    ("管理対象の印が付いている?", "対象外。触らない", "b-k"),
    ("作成から30分以上たっている?", "まだ判定しない(猶予)", "b-k"),
    ("前回も同じ判定だった?", "今回は印だけ。次回まで待つ", "b-k"),
    ("今回の件数は、上限以内?", "何も消さず、異常として知らせる", "b-o"),
], "削除する")
