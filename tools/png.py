#!/usr/bin/env python3
# Target-XS - pictures from PNG files, scaled for a board, as LVGL takes them
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""For the logo of an app (away: logo: in requires.yaml) and the picture behind its page (background:). Python's own means only, so that a build needs nothing more: PNG with 8 bits a
channel - grey, colours, palette, each with or without transparency - and not interlaced, as nearly every program writes it."""
import struct
import zlib

LARGEST = 1024                                          # px: a logo, not a photograph
LARGEST_BACK = 2048                                     # px: the picture behind a page


def read(path, largest=LARGEST):
    """(width, height, [(r, g, b, a), ...])"""
    with open(path, "rb") as f:
        raw = f.read()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("is not a PNG file")
    at, data, pal, clear, head = 8, b"", b"", b"", None
    while at + 8 <= len(raw):
        n, kind = struct.unpack(">I4s", raw[at:at + 8])
        body = raw[at + 8:at + 8 + n]
        at += 12 + n
        if kind == b"IHDR":
            head = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            pal = body
        elif kind == b"tRNS":
            clear = body
        elif kind == b"IDAT":
            data += body
    w, h, bits, kind, _, _, lace = head or (0,) * 7
    if bits != 8 or lace or kind not in (0, 2, 3, 4, 6):
        raise ValueError("has to have 8 bits a channel and no interlacing; save it anew as an ordinary PNG")
    if not 0 < w <= largest or not 0 < h <= largest:
        raise ValueError("is %d x %d px; at most %d x %d" % (w, h, largest, largest))
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[kind]
    flat, line, out = zlib.decompressobj().decompress(data, (w * ch + 1) * h), bytearray(w * ch), []
    if len(flat) != (w * ch + 1) * h:
        raise ValueError("is damaged")
    for y in range(h):
        how, row = flat[y * (w * ch + 1)], bytearray(flat[y * (w * ch + 1) + 1:(y + 1) * (w * ch + 1)])
        for i in range(len(row)):
            a, b, c = row[i - ch] if i >= ch else 0, line[i], line[i - ch] if i >= ch else 0
            p = a + b - c
            near = min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]
            row[i] = (row[i] + (0, a, b, (a + b) // 2, near)[how]) & 255
        line = row
        for x in range(w):
            v = row[x * ch:x * ch + ch]
            if kind == 3:
                out.append((*pal[v[0] * 3:v[0] * 3 + 3], clear[v[0]] if v[0] < len(clear) else 255))
            else:
                out.append((*(v[:3] if ch > 2 else v[:1] * 3), v[-1] if ch in (2, 4) else 255))
    return w, h, out


def scale(w, h, px, tall):
    """the picture tall px high: each point the mean of what it covers, by its weight and its opacity"""
    H, W = tall, max(1, round(w * tall / h))
    out = []
    for y in range(H):
        for x in range(W):
            x0, x1, y0, y1 = x * w / W, (x + 1) * w / W, y * h / H, (y + 1) * h / H
            s, area = [0.0] * 4, 0.0
            for j in range(int(y0), min(h, int(y1 - 1e-9) + 1)):
                for i in range(int(x0), min(w, int(x1 - 1e-9) + 1)):
                    k = (min(i + 1, x1) - max(i, x0)) * (min(j + 1, y1) - max(j, y0))
                    p = px[j * w + i]
                    area += k
                    s[3] += k * p[3]
                    for c in range(3):
                        s[c] += k * p[3] * p[c]
            out.append((*(round(v / s[3]) if s[3] else 0 for v in s[:3]), round(s[3] / area)))
    return W, H, out


def header(path, tall, head):
    """devlogo.h: the picture as a constant of LVGL"""
    w, h, px = scale(*read(path), tall)
    plane = b"".join(struct.pack("<H", (r >> 3) << 11 | (g >> 2) << 5 | b >> 3) for r, g, b, _ in px) + bytes(p[3] for p in px)
    rows = "\n".join("    " + ", ".join("0x%02x" % v for v in plane[i:i + 24]) + "," for i in range(0, len(plane), 24))
    return "%s\nstatic const uint8_t LOGO_DATA[] = {\n%s\n};\nstatic const lv_image_dsc_t LOGO = {.header = {.magic = LV_IMAGE_HEADER_MAGIC, .cf = LV_COLOR_FORMAT_RGB565A8, " \
           ".w = %d, .h = %d, .stride = %d}, .data_size = sizeof LOGO_DATA, .data = LOGO_DATA};\n" % (head, rows, w, h, 2 * w)


# ---- the picture behind a page -----------------------------------------------------------------------------------------
def _means(n, at, size, N):
    """for each of N points: which of the n source points from at on, size wide, it is the mean of, and their weights"""
    out = []
    for i in range(N):
        a, b = at + i * size / N, at + (i + 1) * size / N
        if b - a < 1:                                   # larger than the source: between the two nearest points
            c = min(max((a + b) / 2 - 0.5, 0), n - 1)
            k = min(int(c), n - 2) if n > 1 else 0
            out.append([(k, 1 - (c - k)), (min(k + 1, n - 1), c - k)])
            continue
        js = range(int(a), min(n, int(b - 1e-9) + 1))
        w = [min(j + 1, b) - max(j, a) for j in js]
        out.append([(j, x / sum(w)) for j, x in zip(js, w)])
    return out


def cover(w, h, px, W, H, focus=(50, 50)):
    """the picture cut and scaled so that it fills W x H; focus: the point, in percent of the picture, that stays in view, as
    near to the middle as the picture allows. Three lists, one for each colour, 0..255"""
    k = min(w / W, h / H)
    cw, ch = W * k, H * k
    x0 = min(max(focus[0] * w / 100 - cw / 2, 0), w - cw)
    y0 = min(max(focus[1] * h / 100 - ch / 2, 0), h - ch)
    cols, rows, out = _means(w, x0, cw, W), _means(h, y0, ch, H), []
    need = sorted({j for r in rows for j, _ in r})
    for c in range(3):
        line = {}
        for j in need:
            src = [p[c] * p[3] // 255 for p in px[j * w:(j + 1) * w]]
            line[j] = [sum([src[i] * f for i, f in m]) for m in cols]
        plane = []
        for m in rows:
            if len(m) == 1:
                plane += line[m[0][0]]
            else:
                parts = [[v * f for v in line[j]] for j, f in m]
                plane += [sum(v) for v in zip(*parts)]
        out.append(plane)
    return out


def _light(v):
    """how bright a value 0..255 of a screen is, 0..1 (sRGB)"""
    v = min(max(v, 0), 255) / 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def luminance(r, g, b):
    return 0.2126 * _light(r) + 0.7152 * _light(g) + 0.0722 * _light(b)


def shade(rgb, W, H, texts, contrast=4.5):
    """makes the picture darker behind light text, brighter behind dark text, only where and as much as it needs: contrast is that
    of WCAG 2.2, 4.5 : 1, and 19 of 20 points behind a text reach it. texts: [(x, y, w, h, (r, g, b))]. How much, for each text"""
    soft, much, table = max(4, min(W, H) // 12), [], [_light(v) for v in range(256)]
    veil, goal = [0.0] * (W * H), [0] * (W * H)
    for x, y, w, h, colour in texts:
        lt = luminance(*colour)
        to = 0 if lt > 0.18 else 255                    # as far from the text as possible
        pts = [j * W + i for j in range(max(0, y), min(H, y + h), 2) for i in range(max(0, x), min(W, x + w), 2)]
        a = 0.0
        while pts and a < 1:
            ls = sorted(0.2126 * table[int(rgb[0][p] * (1 - a) + to * a)] + 0.7152 * table[int(rgb[1][p] * (1 - a) + to * a)] +
                        0.0722 * table[int(rgb[2][p] * (1 - a) + to * a)] for p in pts)
            worst = ls[int(len(ls) * 0.95)] if to == 0 else ls[int(len(ls) * 0.05)]
            if (max(lt, worst) + 0.05) / (min(lt, worst) + 0.05) >= contrast:
                break
            a = min(1, a + 0.02)
        much.append(round(a, 2))
        if a <= 0:
            continue
        for j in range(max(0, y - soft), min(H, y + h + soft)):
            dy = max(y - j, j - (y + h - 1), 0)
            for i in range(max(0, x - soft), min(W, x + w + soft)):
                dx = max(x - i, i - (x + w - 1), 0)
                d = (dx * dx + dy * dy) ** 0.5 / soft
                if d < 1:
                    v = a * (1 - d * d * (3 - 2 * d))
                    if v > veil[j * W + i]:
                        veil[j * W + i], goal[j * W + i] = v, to
    for c in range(3):
        rgb[c] = [v * (1 - a) + t * a if a else v for v, a, t in zip(rgb[c], veil, goal)]
    return much


def rgb565(rgb, W, H):
    """65536 colours; what a point loses goes to its neighbours (Floyd-Steinberg), so an even slope has no steps"""
    out = [0] * (W * H)
    for c, (top, shift) in enumerate(((31, 11), (63, 5), (31, 0))):
        plane, k, back = rgb[c], top / 255, 255 / top
        nxt = [0.0] * (W + 2)
        for y in range(H):
            err, nxt, carry = nxt, [0.0] * (W + 2), 0.0
            for x in range(W):
                v = plane[y * W + x] + carry + err[x + 1]
                q = int(v * k + 0.5)
                q = 0 if q < 0 else top if q > top else q
                e = v - q * back
                e = 0.0 if e > 32 or e < -32 else e
                carry = e * 0.4375
                nxt[x] += e * 0.1875
                nxt[x + 1] += e * 0.3125
                nxt[x + 2] += e * 0.0625
                out[y * W + x] |= q << shift
    return out


def back_header(px, W, H, head):
    """devback.h: the picture behind the page, two points in each number"""
    px = px + [0] * (len(px) % 2)
    two = ["0x%08x" % (px[i] | px[i + 1] << 16) for i in range(0, len(px), 2)]
    rows = "\n".join(",".join(two[i:i + 16]) + "," for i in range(0, len(two), 16))
    return "%s\n#define APP_BACK_THERE 1\nstatic const uint32_t BACK_DATA[] = {\n%s\n};\nstatic const lv_image_dsc_t BACK = {.header = {.magic = LV_IMAGE_HEADER_MAGIC, " \
           ".cf = LV_COLOR_FORMAT_RGB565, .w = %d, .h = %d, .stride = %d}, .data_size = %d, .data = (const uint8_t*)BACK_DATA};\n" % (head, rows, W, H, 2 * W, 2 * W * H)
