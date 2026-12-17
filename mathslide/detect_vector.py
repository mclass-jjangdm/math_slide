"""글자가 윤곽선(벡터 도형)으로 바뀐 PDF에서 문제 영역을 찾는다. (글자 정보도 없고, 스캔본도 아님)

예: 동아출판 중학 수학 교과서(2022 개정). 글자 하나하나가 색칠된 도형으로 들어 있어서 get_text()가 비어 있다.
번호 글자는 색으로 알아본다. 이 교과서의 문제 표지는 다음과 같다.

  · 문제 N     '문제' 검은 글자 + 갈색(0.80,0.56,0.34) 큰 번호        → 각 절의 문제
  · 해결해요 N  한쪽 가장자리에 청록(0.00,0.50,0.51) 큰 번호 (두 단)   → 각 절 끝의 연습 문제
  · 단원 마무리 N  밝은 갈색+짙은 갈색 두 자리 번호(01, 02 …)         → 단원 끝의 문제

'예제'(풀이가 같이 인쇄됨)와 '수학 집짓기'·'생각 넓히기' 같은 활동은 문제로 잡지 않는다.
이 표지 색이 하나도 없으면 빈 목록을 돌려주고, 호출한 쪽이 이미지 분석으로 넘어간다.
"""
import pymupdf

import detect

# (이름, 번호 글자 색, 번호 글자 높이 범위)
KINDS = {
    "mun": ((0.80, 0.56, 0.34), (13, 18)),
    "hae": ((0.00, 0.50, 0.51), (12, 17)),
    "mar": ((0.47, 0.32, 0.30), (12, 17)),
}
MAR_LIGHT = (0.70, 0.59, 0.56)   # 단원 마무리 번호의 앞자리 '0' 색
FOOT = 0.935


def _near(c, ref, tol=0.04):
    return c is not None and len(c) == 3 and all(abs(a - b) <= tol for a, b in zip(c, ref))


def _glyphs(page):
    """번호 글자 후보: 종류별로 (x0, y0, x1, y1) 목록."""
    out = {k: [] for k in KINDS}
    out["mar_l"] = []
    for d in page.get_drawings():
        f = d.get("fill")
        if not f or len(d.get("items", ())) < 5:
            continue
        r = d["rect"]
        if r.width > 16:
            continue
        for k, (col, (h0, h1)) in KINDS.items():
            if _near(f, col) and h0 <= r.height <= h1:
                out[k].append((r.x0, r.y0, r.x1, r.y1))
        if _near(f, MAR_LIGHT) and 12 <= r.height <= 17:
            out["mar_l"].append((r.x0, r.y0, r.x1, r.y1))
    return out


def _runs(gs, gap=6.5):
    """같은 줄에서 붙어 있는 글자들을 번호 하나로 묶는다."""
    gs = sorted(gs, key=lambda g: (round(g[1] / 6), g[0]))
    runs = []
    for g in gs:
        for r in runs:
            if abs(r[1] - g[1]) <= 4 and -2 <= g[0] - r[2] <= gap:
                r[0], r[1], r[2], r[3] = min(r[0], g[0]), min(r[1], g[1]), max(r[2], g[2]), max(r[3], g[3])
                r[4] += 1
                break
        else:
            runs.append([g[0], g[1], g[2], g[3], 1])
    return runs


def _mun_left(page, x0, y0, y1):
    """'문제' 두 글자(검은색)의 왼쪽 끝. 못 찾으면 번호 왼쪽 40pt."""
    xs = []
    for d in page.get_drawings():
        f = d.get("fill")
        r = d["rect"]
        if f and f == (0.0, 0.0, 0.0) and len(d.get("items", ())) >= 20 and abs(r.y0 - y0) <= 8 and abs(r.y1 - y1) <= 8 \
                and x0 - 34 <= r.x0 < x0 and r.width < 14:
            xs.append(r.x0)
    return min(xs) if xs else x0 - 40


def find_labels(page):
    """이 쪽의 번호 표지: [{kind, x0, y0, x1, y1, left}]"""
    g = _glyphs(page)
    labels = []
    for r in _runs(g["mun"]):
        labels.append({"kind": "mun", "x0": r[0], "y0": r[1], "x1": r[2], "y1": r[3], "left": _mun_left(page, r[0], r[1], r[3])})
    for r in _runs(g["hae"]):
        # 두 자리 이상 번호도 허용하되, 한 쪽의 해결해요 번호는 단 가장자리에서 시작한다
        labels.append({"kind": "hae", "x0": r[0], "y0": r[1], "x1": r[2], "y1": r[3], "left": r[0] - 10})
    mar = g["mar"] + g["mar_l"]
    for r in _runs(mar):
        if r[1] < 0.08 * page.rect.height:
            continue   # 쪽 위의 '단원 마무리' 제목 글자
        if any(abs(r[1] - m[1]) <= 3 and r[0] - 1 <= m[0] <= r[2] + 1 for m in g["mar"]):
            labels.append({"kind": "mar", "x0": r[0], "y0": r[1], "x1": r[2], "y1": r[3], "left": r[0] - 10})
    return labels


def _halves(page):
    """펼침면(가로가 세로보다 훨씬 긴 쪽)이면 좌우 두 쪽으로 나눈다."""
    W, H = page.rect.width, page.rect.height
    return [(0, W / 2), (W / 2, W)] if W > 1.4 * H and W > 900 else [(0, W)]


def detect_vector(doc):
    per = []
    for pn, page in enumerate(doc):
        ls = find_labels(page)
        if ls:
            per.append((pn, page, ls))
    total = sum(len(ls) for _p, _g, ls in per)
    if total < 3:
        return []

    # 해결해요 쪽 → 절(節) 번호. 해결해요가 나온 쪽이 그 절의 마지막 쪽이다.
    hae_pages = sorted({pn for pn, _g, ls in per if any(l["kind"] == "hae" for l in ls)})
    def lesson(pn):
        return 1 + sum(1 for h in hae_pages if h < pn)

    problems = []
    for pn, page, ls in per:
        W, H = page.rect.width, page.rect.height
        foot = FOOT * H
        for hx0, hx1 in _halves(page):
            here = [l for l in ls if hx0 <= l["x0"] < hx1]
            if not here:
                continue
            # 단 나누기: 번호 가로 위치가 비슷한 것끼리
            here.sort(key=lambda l: l["x0"])
            cols = []
            for l in here:
                if cols and abs(l["x0"] - cols[-1][0]["x0"]) < 40:
                    cols[-1].append(l)
                else:
                    cols.append([l])
            for ci, col in enumerate(cols):
                col.sort(key=lambda l: l["y0"])
                left = min(l["left"] for l in col)
                right = (min(l["left"] for l in cols[ci + 1]) - 8) if ci + 1 < len(cols) else hx1 - 22
                for i, l in enumerate(col):
                    top = l["y0"] - 7
                    nxt = (col[i + 1]["y0"] - 7) if i + 1 < len(col) else foot
                    bottom = nxt
                    stop = _stoppers(page, left, right, l["y0"] + 20, nxt)
                    if stop is not None:
                        bottom = min(bottom, stop)
                    if i + 1 == len(col):   # 단의 마지막: 아래 빈틈 뒤의 다른 내용은 뺀다
                        bottom = min(bottom, detect._content_bottom(page, left, right, top, bottom, 45))
                    rect = detect._trim(page, pymupdf.Rect(left, max(0, top), right, bottom), xmin=left)
                    problems.append({
                        "page": pn, "kind": l["kind"], "col": ci, "_y": l["y0"], "_x": hx0,
                        "rect": [round(rect.x0, 1), round(rect.y0, 1), round(rect.x1, 1), round(rect.y1, 1)],
                        "on": True, "answer": None,
                    })
    problems.sort(key=lambda p: (p["page"], p["_x"], p["col"], p["_y"]))

    # 번호 매기기: 글자를 읽지 않고 순서로 정한다 (문제·해결해요는 절마다 1부터, 단원 마무리는 01부터)
    count = {}
    for p in problems:
        les = lesson(p["page"])
        if p["kind"] == "mar":
            key = ("mar",)
            count[key] = count.get(key, 0) + 1
            p["label"] = f"마무리 {count[key]:02d}"
        else:
            key = (p["kind"], les)
            count[key] = count.get(key, 0) + 1
            p["label"] = f"{les}절 {'문제' if p['kind'] == 'mun' else '해결'} {count[key]}"
        for k in ("kind", "_y", "_x"):
            p.pop(k)
        p["mask"] = False
    return problems


def _stoppers(page, left, right, y_from, y_to):
    """문제 사이에 끼어든 다른 활동 상자(수학 집짓기 띠, 예제 상자 등)의 윗쪽 y. 없으면 None."""
    best = None
    w = right - left
    for d in page.get_drawings():
        f = d.get("fill")
        r = d["rect"]
        if not f or len(f) != 3 or min(f) > 0.995 or r.height < 20 or r.height > 0.6 * page.rect.height:
            continue
        if r.width < 0.55 * w or r.x1 <= left or r.x0 >= right:
            continue
        if not (y_from < r.y0 < y_to):
            continue
        # 밝은 색조 바탕(예제 상자·활동 띠)만. 어두운 선·그림 바탕은 제외
        if min(f) < 0.5 or max(f) - min(f) < 0.03:
            continue
        best = r.y0 if best is None else min(best, r.y0)
    return None if best is None else best - 4
