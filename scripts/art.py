"""Draw the atlas's isometric cache diagram, site mark and method illustrations."""

from math import sin
from pathlib import Path
from random import Random

assets = Path(__file__).resolve().parents[1] / "docs" / "assets"


def save(name, w, h, shapes, title):
    text = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img"><title>{title}</title>\n'
    (assets / f"{name}.svg").write_text(text + "\n".join(shapes) + "\n</svg>\n")


def poly(points, color, edge="none", width=0.65, opacity=1):
    coords = " ".join(f"{x:g},{y:g}" for x, y in points)
    return f'<polygon points="{coords}" fill="{color}" stroke="{edge}" stroke-width="{width}" stroke-linejoin="round" opacity="{opacity}"/>'


def path(d, color, w=1, extra=""):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {extra}/>'


def cube(x, y, r, h, palette, ratio=0.47):
    a, b, c, d = palette
    u = round(r * ratio, 3)
    top = [(x, y - u), (x + r, y), (x, y + u), (x - r, y)]
    left = [(x - r, y), (x, y + u), (x, y + u + h), (x - r, y + h)]
    right = [(x, y + u), (x + r, y), (x + r, y + h), (x, y + u + h)]
    return poly(left, b, d, 0.6) + poly(right, c, d, 0.6) + poly(top, a, d, 0.7)


def stack():
    rng = Random(87)
    sky = [
        """<defs>
<radialGradient id="halo"><stop stop-color="#4cc8cf" stop-opacity=".18"/><stop offset="1" stop-color="#4cc8cf" stop-opacity="0"/></radialGradient>
<linearGradient id="grid" x1="0%" y1="0%" x2="100%" y2="0%"><stop stop-color="#77cdda" stop-opacity="0"/><stop offset=".48" stop-color="#77cdda" stop-opacity=".26"/><stop offset="1" stop-color="#77cdda" stop-opacity="0"/></linearGradient>
<linearGradient id="base"><stop stop-color="#135659"/><stop offset=".55" stop-color="#163b57"/><stop offset="1" stop-color="#1b2d60"/></linearGradient>
<linearGradient id="foil"><stop stop-color="#45e8c6" stop-opacity=".55"/><stop offset="1" stop-color="#7d9cff" stop-opacity=".4"/></linearGradient>
<filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3.4"/></filter>
</defs>""",
        '<ellipse cx="306" cy="190" rx="298" ry="180" fill="url(#halo)"/>',
    ]
    for sign in [-1, 1]:
        for t in range(-6, 7):
            sky.append(
                path(
                    f"M25 {192 + t * 25 - sign * 137}l550 {sign * 275}",
                    "url(#grid)",
                    0.8,
                    'stroke-dasharray="2 5"',
                )
            )
    # The uninterrupted signal lines sit behind the cache planes.
    for side in [-1, 1]:
        for i in range(5):
            x = 300 + side * 125
            y = 152 + i * 9
            d = f"M{x} {y}l{side * 80} -40h{side * (30 + i * 10)}l{side * 29} -14"
            color = "#64eacc" if side < 0 else "#abb8ff"
            sky.append(path(d, color, 0.85, 'opacity=".4"'))
            if i in [0, 3]:
                sky.append(
                    f'<circle cx="{x + side * (139 + i * 10)}" cy="{y - 54}" r="2" fill="{color}"/>'
                )
    for side in [-1, 1]:
        for i in range(3):
            x = 300 + side * 110
            y = 240 + i * 11
            d = f"M{x} {y}l{side * 95} 47.5h{side * (36 - i * 8)}l{side * 35} 17.5"
            color = ["#58f0cc", "#a0b8ff"][side > 0]
            sky.append(path(d, color, 0.8, 'opacity=".6"'))
            sky.append(
                f'<circle cx="{x + side * (166 - i * 8)}" cy="{y + 65}" r="1.8" fill="{color}"/>'
            )
    for layer in range(3):
        y = 245 - 60 * layer
        r = 198
        sky.append(
            cube(300, y, r, 8, ("url(#base)", "#0c404a", "#152f53", "#529ca8"), 0.5)
        )
        sky.append(
            poly(
                [(300, y - r / 2), (498, y), (300, y + r / 2), (102, y)],
                "url(#foil)",
                "#9feadf",
                1,
                0.62,
            )
        )
        sky.append(path(f"M102 {y + 4}l198 99 198 -99", "#89ebf0", 1, 'opacity=".54"'))
        for side in [-1, 1]:
            for n in range(3):
                x = 300 + side * (153 + n * 8)
                sy = y + (198 - abs(300 - x)) * 0.5 + 4
                sky.append(
                    path(
                        f"M{x} {sy}l{side * 4} -2",
                        "#97ffe6" if side == -1 else "#acbaff",
                        2,
                    )
                )
        # Cubes are drawn back to front to preserve occlusion.
        for s in range(14):
            for a in range(7):
                b = s - a
                if b < 0 or b > 6:
                    continue
                x = 300 + (a - b) * 27
                yy = y + (a + b - 6) * 13.5
                warm = (a, b) in [(4, 2), (4, 3), (4, 4)]
                lift = 0
                if layer < 2:
                    palette = (
                        ("#287a85", "#195564", "#102e49", "#57a8ae")
                        if b >= a
                        else ("#33577f", "#2a4973", "#172f55", "#708fc8")
                    )
                    if (a + b + layer) % 4 == 0:
                        palette = (
                            ("#5ac8ba", "#188e85", "#12646f", "#8cedd9")
                            if b >= a
                            else ("#6e8de4", "#465cad", "#2b4188", "#9cbbff")
                        )
                elif b >= a:
                    palette = rng.choice(
                        [
                            ("#80edd2", "#2dafa2", "#187976", "#a6ffe9"),
                            ("#5fdfc5", "#22a08e", "#156f76", "#8bffe7"),
                            ("#a1ffe1", "#4bc2b2", "#238988", "#defff3"),
                        ]
                    )
                else:
                    palette = rng.choice(
                        [
                            ("#9eacff", "#526dc9", "#34438c", "#cbd5ff"),
                            ("#82abff", "#407fd2", "#2a559f", "#c2dbff"),
                            ("#b6c0ff", "#758be7", "#5159a1", "#d5dcff"),
                        ]
                    )
                if warm:
                    palette = ("#ffd89b", "#f59e5c", "#c96c39", "#ffedce")
                    if layer == 2:
                        lift = 32 if b == 3 else 20
                if layer == 2 and (a, b) in [
                    (0, 0),
                    (0, 4),
                    (5, 0),
                    (2, 1),
                    (1, 2),
                    (3, 5),
                ]:
                    lift = {
                        (0, 0): 18,
                        (0, 4): 26,
                        (5, 0): 34,
                        (1, 2): 14,
                        (2, 1): 44,
                        (3, 5): 24,
                    }[(a, b)]
                if lift:
                    for dx in [-12, 12]:
                        sky.append(
                            path(
                                f"M{x + dx} {yy - 2}v-{lift + 2}",
                                "#a9eee9",
                                0.85,
                                'stroke-dasharray="2 3"',
                            )
                        )
                sky.append(cube(x, yy - 12 - lift, 24, 11, palette, 0.5))
    for x, y, color in [
        (102, 125, "#87ffdd"),
        (498, 125, "#98b0ff"),
        (300, 224, "#9ad9fd"),
    ]:
        sky.append(
            path(f"M{x} {y}v128", color, 0.85, 'stroke-dasharray="3 4" opacity=".75"')
        )
        for i in range(3):
            sky.append(
                f'<circle cx="{x}" cy="{y + 60 * i}" r="5" fill="{color}" filter="url(#glow)"/><circle cx="{x}" cy="{y + 60 * i}" r="2" fill="white"/>'
            )
    for x, y, sgn, text, color in [
        (214, 75, -1, "KEYS", "#83efcf"),
        (418, 62, 1, "VALUES", "#b7c5ff"),
    ]:
        sky.append(path(f"M{x} {y}l{sgn * 44} -22h{sgn * 60}", color, 1))
        sky.append(
            f'<circle cx="{x}" cy="{y}" r="2.8" fill="{color}"/><text text-anchor="middle" x="{x + sgn * 74}" y="{y - 30}" font-family="monospace" font-size="11" letter-spacing="2" fill="{color}">{text}</text>'
        )
    for x, y in [
        (63, 69),
        (568, 185),
        (65, 229),
        (504, 332),
        (178, 318),
        (340, 25),
        (229, 341),
    ]:
        sky.append(path(f"M{x - 3} {y}h6m-3 -3v6", "#9dbfcd", 0.9))
    save(
        "cache",
        600,
        374,
        sky,
        "Three planes of cached keys and values. Selected positions are lifted above the top plane.",
    )


def emblem():
    shapes = []
    for i, color in enumerate(("#687ffc", "#48b6ba", "#72f2c9")):
        y = 32 - i * 10
        shapes.append(
            poly([(24, y - 10), (45, y), (24, y + 10), (3, y)], color, "#091b23", 2)
        )
    save("mark", 48, 46, shapes, "KV Cache Atlas")


def features():
    def dots(xs, ys, color):
        return "".join(
            f'<circle cx="{x}" cy="{y}" r="1" fill="{color}" opacity=".28"/>'
            for x in xs
            for y in ys
        )

    art = [dots(range(10, 341, 14), range(9, 97, 13), "#169278")]
    for idx in range(30):
        y = 52 - 22 * sin(idx * 0.37) - 9 * sin(idx * 1.39)
        x = 25 + idx * 4
        art.append(path(f"M{x} 82V{y:.1f}", "#127d6e", 2.45))
    arrow = path("M158 52h25m-7 -7 7 7-7 7", "#354758", 1.8)
    art.append(arrow)
    for a in range(10):
        for b in range(6):
            ink = ["#b2e0cf", "#37b897", "#087f70", "#125c58"][
                int(
                    1.7 + 1.1 * sin(a * 0.8 + b * 0.51) + 0.69 * sin(a * 0.96 - b * 0.8)
                )
            ]
            art.append(
                f'<rect x="{205 + a * 11}" y="{20 + b * 11}" width="9" height="9" rx="1.4" fill="{ink}"/>'
            )
    save(
        "turboquant",
        340,
        104,
        art,
        "Quantization turns continuous values into compact codes",
    )
    art = [dots(range(10, 341, 14), range(9, 97, 13), "#8c76e2")]
    for i in range(4):
        y = 17 + i * 23
        art.append(path(f"M116 {y}h25Q152 {y} 162 52Q172 52 191 52h18", "#7e67c9", 1.3))
        for j in range(8):
            art.append(
                f'<rect x="{26 + j * 11}" y="{y - 6}" width="9" height="13" rx="2" fill="{["#c9baf9", "#a391ec", "#7158cd", "#4a3e92"][i]}"/>'
            )
    for j in range(8):
        art.append(
            f'<rect x="{215 + j * 12}" y="41" width="10" height="22" rx="2" fill="{["#5945ac", "#947bea"][j % 2]}"/>'
        )
    save(
        "lastkv", 340, 104, art, "Layer-specific histories converge into shared storage"
    )
    art = [dots(range(10, 341, 14), range(9, 97, 13), "#e48b55")]
    for j in range(4):
        for i in range(5):
            x, y = 31 + i * 21, 18 + j * 18
            art.append(
                f'<rect x="{x}" y="{y}" width="18" height="14" rx="2" fill="{["#efa26d", "#ffc694", "#da7041", "#fac39b"][(i + j) % 4]}"/>'
            )
    art.append(arrow)
    for j in range(2):
        for i in range(12):
            x, y = 206 + 9 * i, 39 + 13 * j
            art.append(
                f'<rect x="{x}" y="{y}" width="7" height="11" rx="1.5" fill="{["#db672a", "#f4a664", "#9e461e"][(i + j * 4) % 3]}"/>'
            )
    art.append(path("M201 73v5h115v-5", "#c56f3c", 1.4))
    save("kvbits", 340, 104, art, "One fixed-width code per historical token")


if __name__ == "__main__":
    stack()
    emblem()
    features()


def badges():
    for key, left, right, color in [
        ("pages", "GitHub Pages", "explore", "#117260"),
        ("release", "release", "v1.12.0", "#504499"),
        ("techniques", "techniques", "235", "#185f80"),
        ("papers", "papers", "1,187", "#a45027"),
        ("matrix", "project pairs", "429", "#096958"),
        ("checks", "M5 Pro", "360 lookups", "#117260"),
        ("depth", "36 layers", "1,536 answers", "#117260"),
        ("seeds", "3 seeds", "804 answers", "#16645c"),
        ("allocation", "KV allocation", "816 answers", "#6851a3"),
        ("reuse", "cache reuse", "840 answers", "#117260"),
        ("visibility", "query visibility", "210 runs", "#5949a1"),
        ("long", "8K-64K", "252 pairs", "#6545a1"),
        ("tasks", "task pilot", "252 answers", "#086255"),
    ]:
        w1, w2 = len(left) * 7 + 15, len(right) * 7 + 15
        parts = [
            f'<rect width="{w1 + w2}" height="24" rx="5" fill="#172e39"/>',
            f'<path d="M{w1},0h{w2 - 5}q5,0 5,5v14q0,5 -5,5h-{w2 - 5}z" fill="{color}"/>',
        ]
        for x, label in [(w1 / 2, left), (w1 + w2 / 2, right)]:
            parts.append(
                f'<text x="{x}" y="16" font-family="Verdana,Arial,sans-serif" font-size="12" fill="white" text-anchor="middle">{label}</text>'
            )
        save("badge-" + key, w1 + w2, 24, parts, left + " " + right)


if __name__ == "__main__":
    badges()
