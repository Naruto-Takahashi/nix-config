#!/usr/bin/env python3
"""WCAG コントラスト比の計算と、SVG/HTML 内の色ペアの簡易検査。

使い方:
  contrast.py '#1a1a1a' '#ffffff'          # 2色の比を表示
  contrast.py --palette assets/palette.json  # パレットの定義済みペアを全部検査
  contrast.py --svg 図.svg                  # SVG の fill/stroke の色が白地に対し 3:1 以上か、文字が 4.5:1 以上かを検査

基準 (DADS カラー/アクセシビリティ):
  テキスト 4.5:1 以上 (サイズによらない) / 非テキスト(枠線・図形・矢印) 3:1 以上
"""
import json, re, sys


def lum(h):
    h = h.lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def norm(c):
    c = c.strip().lower()
    if len(c) == 4:
        c = '#' + ''.join(x * 2 for x in c[1:])
    return c


def check_palette(path):
    p = json.load(open(path))
    bad = 0
    for theme, t in p['themes'].items():
        bg = t['bg']
        for name, need in p['rules'].items():
            for role in need['roles']:
                col = t['colors'][role]
                r = ratio(col, bg)
                ok = r >= need['min']
                bad += not ok
                print(f"{'OK ' if ok else 'NG '} [{theme}] {role:10s} {col} on {bg}: {r:5.2f} (>= {need['min']} {name})")
        for fg, onbg in t.get('pairs', []):
            r = ratio(t['colors'][fg], t['colors'][onbg])
            ok = r >= 4.5
            bad += not ok
            print(f"{'OK ' if ok else 'NG '} [{theme}] text {fg} on {onbg}: {r:5.2f} (>= 4.5)")
    return bad


def check_svg(path):
    s = open(path, encoding='utf-8').read()
    bg = '#ffffff'
    m = re.search(r'<rect[^>]*width="100%"[^>]*fill="(#[0-9a-fA-F]{3,6})"', s)
    if m:
        bg = norm(m.group(1))
    bad = 0
    seen = {}
    # 塗り付き rect (後に書かれたものが上に重なる)
    rects = []
    for tag in re.findall(r'<rect\b[^>]*>', s):
        g = lambda k: re.search(k + r'="([^"]+)"', tag)
        fl, x, y, w, h = g('fill'), g('x'), g('y'), g('width'), g('height')
        if fl and x and y and w and h and fl.group(1).startswith('#') and not w.group(1).endswith('%'):
            rects.append((float(x.group(1)), float(y.group(1)), float(w.group(1)), float(h.group(1)), norm(fl.group(1))))
    for tag in re.findall(r'<text\b([^>]*)>', s):
        fill = re.search(r'fill="(#[0-9a-fA-F]{3,6})"', tag)
        tx, ty = re.search(r'\bx="([\d.]+)"', tag), re.search(r'\by="([\d.]+)"', tag)
        if not fill:
            continue
        under = bg
        if tx and ty:
            px, py = float(tx.group(1)), float(ty.group(1)) - 6
            for rx, ry, rw, rh, rc in rects:
                if rx - 400 <= px <= rx + rw + 400 and ry <= py <= ry + rh:
                    # text-anchor=middle の中心 x が rect 内にあるものだけ採用
                    if rx <= px <= rx + rw or 'text-anchor="start"' in tag or 'text-anchor' not in tag and rx <= px <= rx + rw:
                        under = rc
        k = ('text', norm(fill.group(1)), under)
        seen[k] = seen.get(k, 0) + 1
    for tag in re.findall(r'<(?:line|path|rect|circle|polyline|polygon)\b[^>]*>', s):
        st = re.search(r'stroke="(#[0-9a-fA-F]{3,6})"', tag)
        if st:
            k = ('stroke', norm(st.group(1)), bg)
            seen[k] = seen.get(k, 0) + 1
    for (kind, col, under), n in sorted(seen.items()):
        need = 4.5 if kind == 'text' else 3.0
        r = ratio(col, under)
        ok = r >= need
        bad += not ok
        print(f"{'OK ' if ok else 'NG '} {kind:6s} {col} on {under}: {r:5.2f} (>= {need}) x{n}")
    sizes = [float(x) for x in re.findall(r'font-size="([\d.]+)"', s)]
    if sizes:
        ok = min(sizes) >= 14
        bad += not ok
        print(f"{'OK ' if ok else 'NG '} 文字サイズ(viewBox 単位): 最小 {min(sizes)} / 最大 {max(sizes)} (DADS: 16 が基準、14 は付随情報のみ。viewBox 幅 = 表示幅で作る)")
    return bad


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(2)
    if a[0] == '--palette':
        sys.exit(1 if check_palette(a[1]) else 0)
    if a[0] == '--svg':
        sys.exit(1 if check_svg(a[1]) else 0)
    r = ratio(norm(a[0]), norm(a[1]))
    print(f"{r:.2f}:1  テキスト4.5 {'OK' if r >= 4.5 else 'NG'} / 非テキスト3.0 {'OK' if r >= 3 else 'NG'}")
