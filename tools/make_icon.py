"""앱 아이콘 생성: 검은 칠판 + 흰 분필 π + 노란 잘라내기 모서리.
실행: .venv\\Scripts\\python.exe tools\\make_icon.py   → mathslide/static/ 에 icon.ico, icon.png, favicon.svg 를 쓴다.
(같은 도형을 PIL과 SVG 양쪽에 그린다. 모양을 바꾸려면 아래 GEOM만 고치면 된다.)"""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "mathslide" / "static"
BG, EDGE, CHALK, YEL = "#161b22", "#3a4250", "#f5f1e6", "#ffd23f"
# 1024 기준 도형. ("M" 시작점, "L" 직선, "Q" 2차 곡선)
PI = [  # (경로, 굵기)
    ([("M", 285, 390), ("L", 739, 390)], 84),                                   # 윗 가로대
    ([("M", 420, 390), ("L", 402, 680)], 84),                                   # 왼다리
    ([("M", 604, 390), ("L", 606, 650), ("Q", 608, 712, 664, 712), ("Q", 696, 712, 720, 690)], 84),   # 오른다리(갈고리)
]
CROP = [  # 노란 잘라내기 모서리
    ([("M", 172, 318), ("L", 172, 172), ("L", 318, 172)], 46),
    ([("M", 852, 706), ("L", 852, 852), ("L", 706, 852)], 46),
]


def pts(path, n=24):
    out, cur = [], None
    for c in path:
        if c[0] in "ML":
            cur = (c[1], c[2]); out.append(cur)
        else:
            x0, y0 = cur; cx, cy, x1, y1 = c[1:]
            for i in range(1, n + 1):
                t = i / n
                out.append(((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1,
                            (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1))
            cur = (x1, y1)
    return out


def stroke(dr, path, w, col, k):
    """굵은 선: 가는 간격으로 원을 찍어 모서리·곡선이 매끈하게 한다."""
    p = pts(path)
    r = w * k / 2
    dense = []
    for (x0, y0), (x1, y1) in zip(p, p[1:]):
        n = max(1, int(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5 / 3))
        dense += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    dense.append(p[-1])
    for x, y in dense:
        dr.ellipse([x * k - r, y * k - r, x * k + r, y * k + r], fill=col)


def png(size=1024, ss=2):
    k = size * ss / 1024
    im = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([28 * k, 28 * k, 996 * k, 996 * k], radius=210 * k, fill=BG, outline=EDGE, width=int(16 * k))
    for path, w in PI:
        stroke(dr, path, w, CHALK, k)
    for path, w in CROP:
        stroke(dr, path, w, YEL, k)
    return im.resize((size, size), Image.LANCZOS)


def svg():
    def d(path):
        s = ""
        for c in path:
            s += f"{c[0]}{' '.join(str(v) for v in c[1:])} "
        return s.strip()
    g = lambda items, col: "".join(f'<path d="{d(p)}" stroke="{col}" stroke-width="{w}"/>' for p, w in items)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">'
            f'<rect x="28" y="28" width="968" height="968" rx="210" fill="{BG}" stroke="{EDGE}" stroke-width="16"/>'
            '<g fill="none" stroke-linecap="round" stroke-linejoin="round">'
            f'{g(PI, CHALK)}{g(CROP, YEL)}</g></svg>\n')


if __name__ == "__main__":
    big = png(1024)
    big.resize((256, 256), Image.LANCZOS).save(OUT / "icon.png")
    big.save(OUT / "icon.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    (OUT / "favicon.svg").write_text(svg(), encoding="utf-8")
    print("wrote", OUT)
