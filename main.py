"""Take the Broccoli. Please.

One Image: The Fridge at 3 A.M. -- a giant human hand reaches in from the
door light and takes the bait: one huge sweating broccoli offered on a plate,
while the ice cream, cake and cheese hide in the shadow behind the milk.
Pure standard library. Renders 1024x1024 entry.png (2x supersampled).
"""
import math
import os
import struct
import sys
import zlib

W = 1024
SS = 2
S = W * SS


class Canvas:
    def __init__(self):
        self.px = bytearray(S * S * 3)

    def blend(self, x, y, color, alpha=1.0):
        if 0 <= x < S and 0 <= y < S:
            i = (y * S + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(color)
            else:
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - alpha) + color[k] * alpha)

    def row_gradient(self, top, bottom):
        for y in range(S):
            t = y / S
            c = bytes(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            start = y * S * 3
            self.px[start:start + S * 3] = c * S

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(int(y0 * SS), int(y1 * SS)):
            for x in range(int(x0 * SS), int(x1 * SS)):
                self.blend(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (y / SS - cy) / ry
            if abs(dy) > 1:
                continue
            half = rx * math.sqrt(1 - dy * dy)
            for x in range(int((cx - half) * SS), int((cx + half) * SS) + 1):
                self.blend(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            fy = y / SS
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= fy < y2) or (y2 <= fy < y1):
                    nodes.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for x in range(int(nodes[i] * SS), int(nodes[i + 1] * SS) + 1):
                    self.blend(x, y, color, alpha)

    def capsule(self, x1, y1, x2, y2, r, color, alpha=1.0):
        lo_x, hi_x = min(x1, x2) - r, max(x1, x2) + r
        lo_y, hi_y = min(y1, y2) - r, max(y1, y2) + r
        dx, dy = x2 - x1, y2 - y1
        length2 = dx * dx + dy * dy or 1.0
        for y in range(int(lo_y * SS), int(hi_y * SS) + 1):
            fy = y / SS
            for x in range(int(lo_x * SS), int(hi_x * SS) + 1):
                fx = x / SS
                t = max(0.0, min(1.0, ((fx - x1) * dx + (fy - y1) * dy) / length2))
                ddx, ddy = fx - (x1 + t * dx), fy - (y1 + t * dy)
                if ddx * ddx + ddy * ddy <= r * r:
                    self.blend(x, y, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = 60
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.capsule(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def downsample(self):
        out = bytearray(W * W * 3)
        for y in range(W):
            for x in range(W):
                acc = [0, 0, 0]
                for oy in range(SS):
                    base = ((y * SS + oy) * S + x * SS) * 3
                    for ox in range(SS):
                        i = base + ox * 3
                        acc[0] += self.px[i]
                        acc[1] += self.px[i + 1]
                        acc[2] += self.px[i + 2]
                j = (y * W + x) * 3
                n = SS * SS
                out[j] = acc[0] // n
                out[j + 1] = acc[1] // n
                out[j + 2] = acc[2] // n
        return out


def write_png(path, rgb):
    raw = bytearray()
    for y in range(W):
        raw.append(0)
        raw += rgb[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# palette
DARK = (10, 18, 46)
DARK2 = (5, 8, 28)
SHELF = (38, 58, 104)
DOOR = (255, 236, 180)
BULB = (255, 244, 200)
GREEN_D = (24, 110, 52)
GREEN = (46, 160, 72)
GREEN_L = (120, 205, 110)
STALK = (168, 220, 140)
INK = (16, 22, 30)
HAND = (43, 26, 48)
RIM = (255, 214, 150)
PLATE = (240, 244, 250)
PLATE_SH = (170, 185, 210)
MILK = (238, 242, 248)
MILK_BLUE = (70, 130, 210)
PINK = (244, 150, 180)
CREAM = (255, 240, 214)
CHEESE = (250, 196, 60)
CHEESE_D = (222, 158, 34)
SILVER = (200, 212, 228)
SWEAT = (140, 220, 255)


def draw_hiders(c):
    """The good food, crammed in the left shadow behind the milk carton."""
    # cake slice peeking at the back
    c.poly([(96, 700), (250, 640), (250, 780), (96, 800)], (120, 72, 52))
    c.poly([(96, 700), (250, 640), (250, 676), (96, 732)], PINK)
    c.circle(150, 688, 17, (220, 50, 80))          # cherry
    c.capsule(150, 672, 168, 648, 4, GREEN_D)
    c.circle(212, 724, 10, INK)                    # one worried eye
    c.circle(215, 720, 3, (255, 255, 255))
    # ice cream tub, lid ajar, eyes over the rim
    c.poly([(150, 470), (330, 470), (312, 660), (168, 660)], PINK)
    c.poly([(150, 470), (330, 470), (326, 520), (154, 520)], CREAM)
    c.ellipse(240, 468, 92, 26, (255, 248, 235))
    c.poly([(150, 452), (330, 420), (344, 448), (164, 482)], (210, 90, 130))
    c.circle(208, 440, 13, INK)
    c.circle(262, 434, 13, INK)
    c.circle(212, 435, 4, (255, 255, 255))
    c.circle(266, 429, 4, (255, 255, 255))
    c.capsule(300, 470, 352, 392, 9, SILVER)       # spoon stuck in the tub
    c.ellipse(360, 382, 20, 13, SILVER)
    # thumbs up beside the tub, clear of the milk carton
    c.capsule(128, 580, 128, 512, 15, CREAM)
    c.circle(128, 504, 18, CREAM)
    # cheese wedge low left, arm on the long spoon
    c.poly([(70, 880), (300, 800), (300, 920), (70, 920)], CHEESE)
    c.poly([(70, 880), (300, 800), (300, 838), (70, 914)], CHEESE_D)
    for hx, hy, hr in [(150, 872, 20), (232, 862, 14), (196, 900, 11)]:
        c.circle(hx, hy, hr, CHEESE_D)
    c.circle(252, 852, 11, INK)                    # eye watching the hand
    c.circle(255, 848, 3, (255, 255, 255))
    c.capsule(292, 872, 392, 838, 13, CHEESE)      # pushing arm
    # milk carton in front of them all
    c.poly([(300, 560), (420, 560), (420, 900), (300, 900)], MILK)
    c.poly([(300, 560), (360, 500), (420, 560)], MILK)
    c.poly([(360, 500), (420, 560), (420, 900), (360, 900)], (205, 218, 235))
    c.rect(300, 640, 420, 730, MILK_BLUE)
    c.circle(360, 685, 30, (255, 255, 255))
    c.circle(360, 685, 19, MILK_BLUE)
    c.circle(332, 592, 9, INK)                     # milk eyes, looking right
    c.circle(384, 592, 9, INK)
    c.circle(336, 589, 3, (255, 255, 255))
    c.circle(388, 589, 3, (255, 255, 255))
    # the long spoon shoving the offering plate forward, over the milk
    c.capsule(330, 856, 560, 812, 10, SILVER)
    c.ellipse(574, 810, 34, 15, SILVER)
    c.circle(330, 856, 16, CHEESE)



def draw_broccoli(c):
    """The decoy: huge, sweating, surrendering on the offering plate."""
    cx = 585
    # plate
    c.ellipse(cx, 812, 205, 44, PLATE_SH)
    c.ellipse(cx, 800, 205, 44, PLATE)
    c.ellipse(cx, 798, 150, 30, (214, 226, 242))
    # stalk, wide with branch lines into the crown
    c.poly([(cx - 64, 800), (cx - 34, 600), (cx + 34, 600), (cx + 64, 800)], STALK)
    c.poly([(cx + 10, 800), (cx + 34, 600), (cx + 64, 800)], (138, 196, 112))
    c.capsule(cx, 740, cx - 70, 610, 11, (138, 196, 112))
    c.capsule(cx, 740, cx + 70, 610, 11, (138, 196, 112))
    # crown: cluster of big florets
    florets = [
        (cx, 470, 118), (cx - 105, 520, 88), (cx + 105, 520, 88),
        (cx - 70, 425, 80), (cx + 70, 425, 80), (cx, 385, 82),
        (cx - 140, 585, 62), (cx + 140, 585, 62),
    ]
    for fx, fy, fr in florets:
        c.circle(fx, fy, fr, GREEN_D)
    for fx, fy, fr in florets:
        c.circle(fx - 8, fy - 10, fr - 16, GREEN)
    for fx, fy, fr in florets[:6]:
        c.circle(fx - 20, fy - 30, max(14, fr // 4), GREEN_L, alpha=0.7)
    # raised surrender arms in front of the crown
    c.capsule(cx - 80, 620, cx - 200, 470, 16, STALK)
    c.capsule(cx + 80, 620, cx + 198, 465, 16, STALK)
    c.circle(cx - 206, 462, 25, GREEN_L)
    c.circle(cx + 204, 457, 25, GREEN_L)
    # face: eyes squeezed shut, small round mouth
    c.arc(cx - 48, 540, 30, math.radians(200), math.radians(340), 8, INK)
    c.arc(cx + 48, 540, 30, math.radians(200), math.radians(340), 8, INK)
    c.ellipse(cx, 600, 16, 20, INK)
    c.circle(cx - 88, 592, 20, (240, 140, 140), alpha=0.55)
    c.circle(cx + 88, 592, 20, (240, 140, 140), alpha=0.55)
    # one giant sweat drop, plus two small ones flying off
    for sx, sy, sr in [(cx - 205, 420, 30), (cx + 215, 450, 22), (cx - 170, 320, 18)]:
        c.poly([(sx, sy - sr * 1.7), (sx - sr, sy + sr * 0.4), (sx + sr, sy + sr * 0.4)], SWEAT)
        c.circle(sx, sy + sr * 0.35, sr, SWEAT)
        c.circle(sx - sr // 3, sy, max(4, sr // 4), (255, 255, 255))


def draw_hand(c):
    """Giant hand silhouette from the door light, taking the bait."""
    fingers = [
        # (base x, base y, tip x, tip y, radius)
        (900, 545, 735, 600, 31),   # index, reaching over the plate
        (915, 632, 752, 692, 33),   # middle
        (920, 718, 780, 768, 30),   # ring, curling under plate edge
        (915, 796, 818, 832, 25),   # pinky
        (872, 918, 738, 884, 36),   # thumb under the plate, clear gap above
    ]
    # warm rim light first, offset toward the door
    for x1, y1, x2, y2, r in fingers:
        c.capsule(x1 + 10, y1 - 8, x2 + 10, y2 - 8, r, RIM)
    c.poly([(1024, 470), (900, 520), (872, 700), (900, 920), (1024, 960)], RIM)
    # silhouette
    c.poly([(1024, 486), (892, 536), (864, 700), (892, 908), (1024, 946)], HAND)
    for x1, y1, x2, y2, r in fingers:
        c.capsule(x1, y1, x2, y2, r, HAND)
    # fingernails catch the light
    for x1, y1, x2, y2, r in fingers[:4]:
        c.ellipse(x2 + 16, y2 - 6, 17, 11, (120, 92, 130))


def draw_scene(c):
    c.row_gradient(DARK, DARK2)
    # fridge back wall panels and shelves
    for x in (170, 430, 690):
        c.rect(x, 60, x + 6, 964, SHELF, alpha=0.35)
    c.rect(40, 902, 850, 920, SHELF)
    c.rect(40, 902, 850, 908, (90, 120, 175))
    c.rect(40, 300, 560, 314, SHELF, alpha=0.6)
    # bright door opening on the right
    c.poly([(1024, 0), (900, 90), (884, 700), (940, 1024), (1024, 1024)], DOOR)
    c.poly([(1024, 0), (958, 60), (946, 700), (986, 1024), (1024, 1024)],
           (255, 248, 222))
    # bulb and its light cone over the offering
    c.poly([(585, 96), (360, 830), (810, 830)], BULB, alpha=0.16)
    c.poly([(585, 96), (440, 830), (730, 830)], BULB, alpha=0.14)
    c.rect(548, 52, 622, 84, (60, 70, 96))
    c.circle(585, 104, 34, BULB)
    c.circle(585, 104, 52, BULB, alpha=0.35)
    # wall clock: 3:00
    c.circle(118, 150, 62, (226, 234, 246))
    c.circle(118, 150, 52, (24, 34, 64))
    c.capsule(118, 150, 118, 112, 6, (255, 255, 255))
    c.capsule(118, 150, 152, 150, 6, (255, 255, 255))
    c.circle(118, 150, 7, CHEESE)
    draw_hiders(c)
    draw_broccoli(c)
    draw_hand(c)
    # vignette corners
    for vx, vy in [(0, 0), (1024, 0), (0, 1024), (1024, 1024)]:
        c.circle(vx, vy, 340, (0, 0, 10), alpha=0.28)


def main():
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    canvas = Canvas()
    draw_scene(canvas)
    size = write_png(out, canvas.downsample())
    print(out, size)


if __name__ == "__main__":
    main()
