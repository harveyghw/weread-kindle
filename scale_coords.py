#!/usr/bin/env python3
"""把 weread-kindle 的 lua 文件里按 1264×1680 写的绝对屏幕坐标缩放到 1072×1448。

只缩放明确是屏幕坐标的数值（x/y/w/h 在 T()、frame、rect、hline、image、x0/x1= 等位置），
不碰字号、间距、颜色值、版本号等。

策略：按模式匹配，只改"坐标参数位"上的数字，不动别的。
"""
import re, sys, os, glob

OLD_W, OLD_H = 1264, 1680
NEW_W, NEW_H = 1072, 1448
SX = NEW_W / OLD_W  # 0.848
SY = NEW_H / OLD_H  # 0.862

# 居中 x：1264/2=632 → 1072/2=536
CENTER_OLD = 632
CENTER_NEW = 536

def scale_x(v):
    """x 坐标缩放"""
    if v == CENTER_OLD:
        return CENTER_NEW
    return round(v * SX)

def scale_y(v):
    """y 坐标缩放"""
    return round(v * SY)

def is_screen_x(v):
    """判断是否是屏幕 x 坐标（0~1264）"""
    return 0 <= v <= OLD_W

def is_screen_y(v):
    """判断是否是屏幕 y 坐标（0~1680）"""
    return 0 <= v <= OLD_H

def is_screen_w(v):
    """宽度（0~1264）"""
    return 50 <= v <= OLD_W  # 太小的宽度（如字号）不缩放

def is_screen_h(v):
    """高度（50~1680）"""
    return 50 <= v <= OLD_H

def process_file(path):
    with open(path, encoding='utf-8') as f:
        src = f.read()
    out = src
    report = []

    # 模式1: T(x, y, ...) - 文本绘制，第1参数是 x，第2是 y
    # T(632, 400, "正在加载", ...) → T(536, 345, ...)
    def repl_T(m):
        x, y = int(m.group(1)), int(m.group(2))
        nx = scale_x(x) if is_screen_x(x) else x
        ny = scale_y(y) if is_screen_y(y) else y
        if nx != x or ny != y:
            report.append(f"  T({x},{y})→({nx},{ny})")
        return f"T({nx}, {ny},"
    out = re.sub(r'\bT\((\d+),\s*(\d+),', repl_T, out)

    # 模式2: { "frame"/"rect"/"image"/"shade", x, y, w, h, ... }
    # { "frame", 38, 56, 1188, 90, ... } → 缩放 x,y,w,h
    def repl_geom(m):
        kind = m.group(1)
        x, y, w = int(m.group(2)), int(m.group(3)), int(m.group(4))
        h = m.group(5)
        h_int = int(h) if h else None
        nx = scale_x(x) if is_screen_x(x) else x
        ny = scale_y(y) if is_screen_y(y) else y
        nw = round(w * SX) if is_screen_w(w) else w
        nh = ''
        if h_int is not None:
            nh = str(scale_y(h_int) if is_screen_h(h_int) else h_int)
            # 宽度类的高度（如封面高度）用 SY 不对，应该看是不是 x 方向尺寸
            # frame/rect 的 h 是屏幕高度，用 SY；但 image 的 h 可能是图标尺寸
            # 简单处理：h 也按 SY（屏幕坐标）
        if nx != x or ny != y or nw != w:
            report.append(f'  {kind}({x},{y},{w},{h})→({nx},{ny},{nw},{nh})')
        return f'{{ "{kind}", {nx}, {ny}, {nw}, {nh}'
    out = re.sub(r'\{\s*"(\w+)",\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)', repl_geom, out)

    # 模式3: { "hline", x, y, w, ... } - 水平线，x/y/w 是屏幕坐标
    def repl_hline(m):
        x, y, w = int(m.group(1)), int(m.group(2)), int(m.group(3))
        nx = scale_x(x) if is_screen_x(x) else x
        ny = scale_y(y) if is_screen_y(y) else y
        nw = round(w * SX) if is_screen_w(w) else w
        if nx != x or ny != y or nw != w:
            report.append(f"  hline({x},{y},{w})→({nx},{ny},{nw})")
        return f'{{ "hline", {nx}, {ny}, {nw},'
    out = re.sub(r'\{\s*"hline",\s*(\d+),\s*(\d+),\s*(\d+)', repl_hline, out)

    # 模式4: { "vline", x, y, h, ... } - 垂直线
    def repl_vline(m):
        x, y, h = int(m.group(1)), int(m.group(2)), int(m.group(3))
        nx = scale_x(x) if is_screen_x(x) else x
        ny = scale_y(y) if is_screen_y(y) else y
        nh = round(h * SY) if is_screen_h(h) else h
        if nx != x or ny != y or nh != h:
            report.append(f"  vline({x},{y},{h})→({nx},{ny},{nh})")
        return f'{{ "vline", {nx}, {ny}, {nh},'
    out = re.sub(r'\{\s*"vline",\s*(\d+),\s*(\d+),\s*(\d+)', repl_vline, out)

    # 模式5: x0 = N, x1 = N - 按钮区间
    def repl_x0(m):
        v = int(m.group(1))
        nv = scale_x(v) if is_screen_x(v) else v
        if nv != v: report.append(f"  x0={v}→{nv}")
        return f'x0 = {nv}'
    out = re.sub(r'\bx0\s*=\s*(\d+)', repl_x0, out)
    def repl_x1(m):
        v = int(m.group(1))
        nv = scale_x(v) if is_screen_x(v) else v
        if nv != v: report.append(f"  x1={v}→{nv}")
        return f'x1 = {nv}'
    out = re.sub(r'\bx1\s*=\s*(\d+)', repl_x1, out)

    # 模式6: x = N（在表里，可能是屏幕 x）
    # 谨慎：只改大值（>100，避免改小间距）
    def repl_x(m):
        v = int(m.group(1))
        if 100 <= v <= OLD_W:
            nv = scale_x(v)
            if nv != v:
                report.append(f"  x={v}→{nv}")
                return f'x = {nv}'
        return m.group(0)
    out = re.sub(r'\bx\s*=\s*(\d+)', repl_x, out)

    # 模式7: y = N（屏幕 y，大值）
    def repl_y(m):
        v = int(m.group(1))
        if 100 <= v <= OLD_H:
            nv = scale_y(v)
            if nv != v:
                report.append(f"  y={v}→{nv}")
                return f'y = {nv}'
        return m.group(0)
    out = re.sub(r'\by\s*=\s*(\d+)', repl_y, out)

    # 模式8: w = N, h = N（宽高，大值才改）
    def repl_w(m):
        v = int(m.group(1))
        if 100 <= v <= OLD_W:
            nv = round(v * SX)
            if nv != v:
                report.append(f"  w={v}→{nv}")
                return f'w = {nv}'
        return m.group(0)
    out = re.sub(r'\bw\s*=\s*(\d+)', repl_w, out)
    def repl_h(m):
        v = int(m.group(1))
        if 100 <= v <= OLD_H:
            nv = round(v * SY)
            if nv != v:
                report.append(f"  h={v}→{nv}")
                return f'h = {nv}'
        return m.group(0)
    out = re.sub(r'\bh\s*=\s*(\d+)', repl_h, out)

    if out != src:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
        print(f"\n=== {os.path.basename(path)} 改了 {len(report)} 处 ===")
        for r in report[:10]:
            print(r)
        if len(report) > 10:
            print(f"  ... 还有 {len(report)-10} 处")
    else:
        print(f"\n=== {os.path.basename(path)} 无改动 ===")
    return len(report)

total = 0
for f in sorted(glob.glob('kindle/weread/*.lua')):
    # 跳过已经手动改过的（避免重复缩放）
    if f in ['kindle/weread/shelfview.lua', 'kindle/weread/readerview.lua',
             'kindle/weread/bookpreviewview.lua', 'kindle/weread/loginview.lua',
             'kindle/weread/importguideview.lua', 'kindle/weread/storeview.lua',
             'kindle/weread/app.lua', 'kindle/weread/config.lua']:
        print(f"\n=== {os.path.basename(f)} 跳过（已手动改过）===")
        continue
    total += process_file(f)
print(f"\n\n总计改了 {total} 处")
