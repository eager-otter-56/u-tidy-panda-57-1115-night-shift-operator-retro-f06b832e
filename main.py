#!/usr/bin/env python3
"""Night Shift Operator: retro-futuristic mission patch.

Pure-stdlib procedural drawing. Renders at 2x and box-downsamples to
1024x1024 for anti-aliasing, writes PNG with zlib/struct.
Output: $MAKEFUN_OUTPUT_DIR/entry.png if set, else /output/entry.png.
"""
import math
import os
import random
import struct
import zlib

SS = 2
SIZE = 1024

# Palette: mid-century screen print, high contrast
BG = (10, 14, 32)
CREAM = (243, 231, 207)
MOON = (246, 227, 180)
CORAL = (217, 79, 48)
CORAL_LT = (238, 108, 77)
MUSTARD = (242, 193, 78)
TEAL = (53, 181, 165)
TEAL_DK = (18, 59, 74)
NAVY = (16, 27, 51)
INK = (13, 21, 38)
SKY_TOP = (27, 47, 94)
SKY_BOT = (12, 23, 48)


class Canvas:
    def __init__(self, size):
        self.w = size * SS
        self.h = size * SS
        self.rows = [bytearray(self.w * 3) for _ in range(self.h)]

    def span(self, y, x0, x1, color, clip=None):
        if y < 0 or y >= self.h:
            return
        if clip is not None:
            cx, cy, r = clip
            dy = y / SS - cy
            if abs(dy) >= r:
                return
            half = math.sqrt(r * r - dy * dy)
            x0 = max(x0, cx - half)
            x1 = min(x1, cx + half)
        ix0 = max(0, int(math.floor(x0 * SS)))
        ix1 = min(self.w - 1, int(math.ceil(x1 * SS)))
        if ix1 < ix0:
            return
        row = self.rows[y]
        r, g, b = color
        seg = bytes((r, g, b)) * (ix1 - ix0 + 1)
        row[ix0 * 3:(ix1 + 1) * 3] = seg

    def fill_rect(self, x0, y0, x1, y1, color, clip=None):
        for yy in range(int(y0 * SS), int(math.ceil(y1 * SS))):
            self.span(yy, x0, x1, color, clip)

    def fill_circle(self, cx, cy, r, color, clip=None):
        y0 = int(math.floor((cy - r) * SS))
        y1 = int(math.ceil((cy + r) * SS))
        for yy in range(y0, y1 + 1):
            dy = yy / SS - cy
            if abs(dy) >= r:
                continue
            half = math.sqrt(r * r - dy * dy)
            self.span(yy, cx - half, cx + half, color, clip)

    def ring(self, cx, cy, r_out, r_in, color, clip=None):
        y0 = int(math.floor((cy - r_out) * SS))
        y1 = int(math.ceil((cy + r_out) * SS))
        for yy in range(y0, y1 + 1):
            dy = yy / SS - cy
            if abs(dy) >= r_out:
                continue
            half = math.sqrt(r_out * r_out - dy * dy)
            if abs(dy) < r_in:
                ih = math.sqrt(r_in * r_in - dy * dy)
                self.span(yy, cx - half, cx - ih, color, clip)
                self.span(yy, cx + ih, cx + half, color, clip)
            else:
                self.span(yy, cx - half, cx + half, color, clip)

    def fill_polygon(self, pts, color, clip=None):
        ys = [p[1] for p in pts]
        y0 = int(math.floor(min(ys) * SS))
        y1 = int(math.ceil(max(ys) * SS))
        n = len(pts)
        for yy in range(y0, y1 + 1):
            y = yy / SS
            xs = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    t = (y - yy1) / (yy2 - yy1)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], color, clip)

    def thick_line(self, p, q, width, color, clip=None):
        r = width / 2.0
        self.fill_circle(p[0], p[1], r, color, clip)
        self.fill_circle(q[0], q[1], r, color, clip)
        dx, dy = q[0] - p[0], q[1] - p[1]
        length = math.hypot(dx, dy)
        if length < 1e-6:
            return
        nx, ny = -dy / length * r, dx / length * r
        self.fill_polygon(
            [(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny),
             (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)],
            color, clip)

    def stroke_path(self, pts, width, color, clip=None, close=False):
        seq = list(pts) + ([pts[0]] if close else [])
        for a, b in zip(seq, seq[1:]):
            self.thick_line(a, b, width, color, clip)

    def arc_stroke(self, cx, cy, r, a0, a1, width, color, clip=None):
        steps = max(8, int(abs(a1 - a0) * r / 3))
        pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
                cy + r * math.sin(a0 + (a1 - a0) * i / steps))
               for i in range(steps + 1)]
        self.stroke_path(pts, width, color, clip)

    def downsample(self):
        out = []
        for y in range(SIZE):
            r0 = self.rows[y * SS]
            r1 = self.rows[y * SS + 1]
            row = bytearray(SIZE * 3)
            for x in range(SIZE):
                i = x * SS * 3
                j = x * 3
                for c in range(3):
                    row[j + c] = (r0[i + c] + r0[i + 3 + c] +
                                  r1[i + c] + r1[i + 3 + c]) // 4
            out.append(bytes(row))
        return out


def rounded_rect_pts(x0, y0, x1, y1, rad, seg=10):
    pts = []
    for cx, cy, a0 in ((x1 - rad, y0 + rad, -90), (x1 - rad, y1 - rad, 0),
                       (x0 + rad, y1 - rad, 90), (x0 + rad, y0 + rad, 180)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return pts


def sparkle(cv, cx, cy, r, color, clip=None):
    w = r * 0.22
    pts = [(cx, cy - r), (cx + w, cy - w), (cx + r, cy), (cx + w, cy + w),
           (cx, cy + r), (cx - w, cy + w), (cx - r, cy), (cx - w, cy - w)]
    cv.fill_polygon(pts, color, clip)


def crescent_pts(ox, oy, orad, ix, iy, irad):
    """Polygon of circle O minus circle I (crescent opening toward I)."""
    dx, dy = ix - ox, iy - oy
    d = math.hypot(dx, dy)
    a = (orad * orad - irad * irad + d * d) / (2 * d)
    h = math.sqrt(max(0.0, orad * orad - a * a))
    mx, my = ox + a * dx / d, oy + a * dy / d
    p1 = (mx - h * dy / d, my + h * dx / d)
    p2 = (mx + h * dy / d, my - h * dx / d)

    def arc(cx, cy, r, pa, pb, through):
        a0 = math.atan2(pa[1] - cy, pa[0] - cx)
        a1 = math.atan2(pb[1] - cy, pb[0] - cx)
        # pick direction passing near `through` angle
        for sweep in (a1 - a0, a1 - a0 - 2 * math.pi, a1 - a0 + 2 * math.pi):
            mid = a0 + sweep / 2
            if abs((mid - through + math.pi) % (2 * math.pi) - math.pi) < math.pi / 2:
                steps = 72
                return [(cx + r * math.cos(a0 + sweep * i / steps),
                         cy + r * math.sin(a0 + sweep * i / steps))
                        for i in range(steps + 1)]
        return [pa, pb]

    away = math.atan2(-dy, -dx)          # outer arc faces away from I
    toward = math.atan2(dy, dx)          # inner arc bulges toward I side
    outer = arc(ox, oy, orad, p1, p2, away)
    inner = arc(ix, iy, irad, p2, p1, toward)
    return outer + inner


# Hand-built stroke font, glyph box 4 wide x 6 tall.
GLYPHS = {
    'A': [[(0, 6), (2, 0), (4, 6)], [(0.9, 3.9), (3.1, 3.9)]],
    'E': [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3.2, 3)]],
    'F': [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    'G': [[(3.8, 1.3), (2.8, 0.2), (1.2, 0.2), (0.2, 1.4), (0.2, 4.6),
           (1.2, 5.8), (3.0, 5.8), (4, 4.8), (4, 3.5), (2.4, 3.5)]],
    'H': [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    'I': [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)], [(0.6, 6), (3.4, 6)]],
    'N': [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    'O': [[(1, 0), (3, 0), (4, 1.2), (4, 4.8), (3, 6), (1, 6),
           (0, 4.8), (0, 1.2), (1, 0)]],
    'P': [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2.4), (3, 3.4), (0, 3.4)]],
    'R': [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2.4), (3, 3.4), (0, 3.4)],
          [(2.2, 3.4), (4, 6)]],
    'S': [[(3.8, 1.0), (2.8, 0.1), (1.2, 0.1), (0.2, 1.1), (0.2, 2.2),
           (1.2, 3.0), (2.8, 3.0), (3.8, 3.9), (3.8, 5.0), (2.8, 5.9),
           (1.2, 5.9), (0.2, 5.0)]],
    'T': [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    'U': [[(0, 0), (0, 4.6), (1, 5.9), (3, 5.9), (4, 4.6), (4, 0)]],
    ' ': [],
}


def arc_text(cv, text, cx, cy, radius, height, color, top=True):
    unit = height / 6.0
    advance = 5.0 * unit
    total = advance * len(text) - unit  # last glyph has no trailing gap
    stroke = 1.02 * unit
    for i, ch in enumerate(text):
        s = -total / 2 + i * advance + 2 * unit  # arc-length offset of centre
        ang = s / radius
        if top:
            px, py = cx + radius * math.sin(ang), cy - radius * math.cos(ang)
            bx, by = math.cos(ang), math.sin(ang)      # glyph +x (tangent)
            dx, dy = -math.sin(ang), math.cos(ang)     # glyph +y (down)
        else:
            px, py = cx + radius * math.sin(ang), cy + radius * math.cos(ang)
            bx, by = math.cos(ang), -math.sin(ang)
            dx, dy = math.sin(ang), math.cos(ang)
        for line in GLYPHS[ch]:
            pts = [(px + (gx - 2) * unit * bx + (gy - 3) * unit * dx,
                    py + (gx - 2) * unit * by + (gy - 3) * unit * dy)
                   for gx, gy in line]
            cv.stroke_path(pts, stroke, color)


def ellipse_pt(cx, cy, rx, ry, rot, t):
    x, y = rx * math.cos(t), ry * math.sin(t)
    return (cx + x * math.cos(rot) - y * math.sin(rot),
            cy + x * math.sin(rot) + y * math.cos(rot))


def draw():
    cv = Canvas(SIZE)
    C = 512.0
    cv.fill_rect(0, 0, SIZE, SIZE, BG)

    # sparse stars outside the patch
    rng = random.Random(20261217)
    for _ in range(90):
        x, y = rng.uniform(8, 1016), rng.uniform(8, 1016)
        if math.hypot(x - C, y - C) > 492:
            cv.fill_circle(x, y, rng.uniform(1.2, 2.6), (90, 104, 150))

    inner = (C, C, 366.0)

    # patch body: cream edge, coral lettering band, navy field
    cv.fill_circle(C, C, 480, CREAM)
    cv.fill_circle(C, C, 466, CORAL)
    cv.fill_circle(C, C, 374, CREAM)
    cv.fill_circle(C, C, 366, SKY_BOT)

    # sky gradient bands
    for i in range(48):
        y0 = 146 + i * 15.25
        t = i / 47
        col = tuple(int(SKY_TOP[c] + (SKY_BOT[c] - SKY_TOP[c]) * t)
                    for c in range(3))
        cv.fill_rect(146, y0, 878, y0 + 15.5, col, clip=inner)

    # retro horizon stripes
    for y, h, col in ((700, 14, MUSTARD), (726, 20, CORAL_LT),
                      (758, 26, TEAL), (796, 34, (24, 92, 96))):
        cv.fill_rect(146, y, 878, y + h, col, clip=inner)

    # full-moon halo behind the operator, with screen-print craters
    cv.fill_circle(512, 452, 218, MOON, clip=inner)
    for mx, my, mr in ((368, 348, 26), (640, 330, 19), (330, 486, 16),
                       (676, 470, 23), (452, 272, 14)):
        cv.fill_circle(mx, my, mr, (233, 209, 158), clip=inner)

    # stars in the field
    for x, y, r, col in ((238, 300, 22, CREAM), (784, 288, 24, MUSTARD),
                         (796, 478, 16, CREAM), (224, 472, 15, MUSTARD),
                         (676, 208, 15, CREAM), (330, 206, 13, CREAM)):
        sparkle(cv, x, y, r, col, clip=inner)
    for x, y in ((300, 400), (724, 356), (806, 560), (216, 624),
                 (612, 196), (420, 196)):
        cv.fill_circle(x, y, 5, CREAM, clip=inner)

    # orbit ring, back half
    rot = math.radians(-17)
    back = [ellipse_pt(C, 528, 336, 116, rot, math.pi + math.pi * i / 60)
            for i in range(61)]
    cv.stroke_path(back, 13, TEAL, clip=inner)

    # shoulders / torso
    torso = [(330, 884), (378, 732), (646, 732), (694, 884)]
    cv.fill_polygon(torso, NAVY, clip=inner)
    cv.stroke_path([(378, 732), (330, 884)], 10, CREAM, clip=inner)
    cv.stroke_path([(646, 732), (694, 884)], 10, CREAM, clip=inner)
    cv.fill_rect(470, 686, 554, 748, INK)                 # neck
    cv.fill_polygon([(430, 732), (594, 732), (512, 808)], CORAL, clip=inner)
    # chest badge: navy disc, mustard star
    cv.fill_circle(512, 840, 32, NAVY, clip=inner)
    cv.ring(512, 840, 32, 26, CREAM, clip=inner)
    sparkle(cv, 512, 840, 17, MUSTARD, clip=inner)
    for sx in (406, 618):                                  # chest lights
        cv.fill_circle(sx, 800, 9, TEAL, clip=inner)
        cv.fill_circle(sx, 832, 9, CORAL_LT, clip=inner)

    # antenna
    cv.thick_line((512, 344), (512, 272), 12, CREAM, clip=inner)
    cv.fill_circle(512, 256, 25, CORAL, clip=inner)
    cv.ring(512, 256, 25, 18, CREAM, clip=inner)
    cv.fill_circle(512, 256, 8, MUSTARD, clip=inner)

    # head dome
    head = rounded_rect_pts(374, 330, 650, 672, 96)
    cv.fill_polygon(head, INK, clip=inner)
    cv.stroke_path(head, 12, CREAM, clip=inner, close=True)

    # headset band + ear cups
    cv.arc_stroke(512, 512, 172, math.radians(195), math.radians(345),
                  17, MUSTARD, clip=inner)
    for ex in (366, 658):
        cv.fill_circle(ex, 524, 46, CORAL, clip=inner)
        cv.ring(ex, 524, 46, 38, CREAM, clip=inner)
        cv.fill_circle(ex, 524, 22, NAVY, clip=inner)
        cv.fill_circle(ex, 524, 9, TEAL, clip=inner)

    # face visor with glowing eyes
    visor = rounded_rect_pts(414, 448, 610, 596, 66)
    cv.fill_polygon(visor, TEAL_DK, clip=inner)
    cv.stroke_path(visor, 8, TEAL, clip=inner, close=True)
    for ex in (468, 556):
        cv.fill_circle(ex, 514, 27, (120, 84, 20))
        cv.fill_circle(ex, 514, 21, MUSTARD)
        cv.fill_circle(ex, 514, 8, (255, 248, 220))
    for mx in (488, 504, 520, 536):                        # speaker mouth
        cv.thick_line((mx, 552), (mx, 574), 8, CREAM)
    for cx_ in (440, 584):                                 # cheek lights
        cv.fill_circle(cx_, 562, 8, CORAL_LT)

    # orbit ring, front half + satellite
    front = [ellipse_pt(C, 528, 336, 116, rot, math.pi * i / 60)
             for i in range(61)]
    cv.stroke_path(front, 13, TEAL, clip=inner)
    sx, sy = ellipse_pt(C, 528, 336, 116, rot, math.radians(-38))
    cv.fill_circle(sx, sy, 21, CORAL, clip=inner)
    cv.ring(sx, sy, 21, 15, CREAM, clip=inner)
    cv.fill_circle(sx, sy, 6, MUSTARD, clip=inner)
    px, py = ellipse_pt(C, 528, 336, 116, rot, math.radians(152))
    cv.fill_circle(px, py, 14, MUSTARD, clip=inner)
    cv.ring(px, py, 14, 9, CREAM, clip=inner)

    # microphone boom, over the orbit ring so it stays readable
    cv.stroke_path([(648, 560), (618, 618), (576, 636)], 13, CREAM,
                   clip=inner)
    cv.fill_circle(570, 637, 16, CORAL_LT, clip=inner)
    cv.ring(570, 637, 16, 11, CREAM, clip=inner)

    # lettering on the coral band
    arc_text(cv, "NIGHT SHIFT", C, C, 420, 58, CREAM, top=True)
    arc_text(cv, "AI OPERATOR", C, C, 420, 58, CREAM, top=False)
    sparkle(cv, 92, 512, 27, MUSTARD)
    sparkle(cv, 932, 512, 27, MUSTARD)

    # stitched edge + outer keyline
    for i in range(720):
        a = 2 * math.pi * i / 720
        if (i // 9) % 2 == 0:
            cv.fill_circle(C + 473 * math.cos(a), C + 473 * math.sin(a),
                           4.2, NAVY)
    cv.ring(C, C, 482, 478, NAVY)
    return cv


def write_png(rows, path):
    raw = b"".join(b"\x00" + row for row in rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(draw().downsample(), path)
    print(f"wrote {path} {SIZE}x{SIZE} {size} bytes")


if __name__ == "__main__":
    main()
