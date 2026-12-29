"""The Roman capitals in the centre of Roseglass. Coordinates are local
to a 160-unit roundel. Hairlines, broad strokes and cut serifs are separate
so the same initial can be printed in metal or in a single ink.
"""
from press import Plate


def capital(c):
    p = Plate()

    def fill(*pts):
        p.fill('ivory', list(pts), True)

    def stroke(*pts, width=6):
        p.stroke('ivory', list(pts), width, True, square=True)

    def serif(x, y, top=True, r=17):
        d = -1 if top else 1
        fill((x-r, y), (x+r, y), (x+r, y+d*3), (x, y+d*10), (x-r, y+d*3))

    def stem(x, bottom=-47, top=47, width=14, head=True, foot=True):
        stroke((x, bottom), (x, top), width=width)
        if head:
            serif(x, top)
        if foot:
            serif(x, bottom, False)

    def bar(left, right, y, top, tip=True):
        stroke((left, y), (right, y))
        if tip:
            d = -1 if top else 1
            fill((right-17, y-d*3), (right, y-d*3), (right+3, y+d*15),
                 (right-1, y+d*15), (right-8, y+d*4), (right-17, y+d*3))

    def bowl(x, right, top, bottom):
        mid = (top+bottom)/2
        fill((x, top), (right-7, top+3, right, mid+16, right, mid),
             (right, bottom+10, right-11, bottom-2, x, bottom), (x, bottom+6),
             (right-24, bottom+4, right-15, bottom+8, right-15, mid),
             (right-15, top-9, right-29, top-4, x, top-6))

    def round_letter():
        fill((1, 50), (-30, 50, -46, 28, -46, 0), (-46, -31, -28, -50, 0, -50),
             (0, -44), (-21, -44, -30, -18, -30, 6), (-30, 34, -17, 44, 1, 44))

    if c == 'A':
        stroke((-37, -45), (-1, 48))
        stroke((-4, 45), (32, -45), width=15)
        stroke((-24, -15), (23, -15))
        serif(-36, -47, False, 12)
        serif(32, -47, False)
    elif c in 'BPR':
        stem(-27)
        if c == 'B':
            bowl(-26, 30, 47, 0)
            bowl(-26, 36, 6, -47)
        else:
            bowl(-26, 34, 47, -7)
            if c == 'R':
                fill((-14, -4), (25, 1, 20, -42, 46, -45), (46, -49),
                     (16, -53, 12, -42, 2, -23), (-4, -9, -7, -7, -14, -7))
    elif c in 'CG':
        round_letter()
        stroke((0, 47), (20, 47, 32, 38, 36, 25))
        fill((34, 45), (38, 45), (39, 19), (34, 19), (23, 42))
        stroke((0, -47), (23, -47, 33, -36, 39, -26))
        if c == 'G':
            stem(31, -37, 0, 13, True, False)
    elif c == 'D':
        stem(-30)
        bowl(-29, 43, 47, -47)
    elif c in 'EF':
        stem(-25)
        bar(-25, 31, 44, True)
        bar(-25, 20, 4, True, False)
        stroke((20, -8), (20, 16), width=5)
        if c == 'E':
            bar(-25, 36, -44, False)
    elif c == 'H':
        stem(-31)
        stem(31)
        stroke((-31, 2), (31, 2))
    elif c == 'I':
        stem(0, width=17)
        serif(0, 47, True, 24)
        serif(0, -47, False, 24)
    elif c == 'J':
        stem(15, -18, 47, 15, True, False)
        fill((22, -17), (23, -54, -10, -53, -27, -41), (-27, -34),
             (-19, -45, 10, -52, 8, -16))
        p.dot('ivory', -24, -33, 8, mono=True)
    elif c == 'K':
        stem(-28)
        stroke((-26, -11), (26, 44))
        stroke((-9, 6), (31, -45), width=14)
        serif(26, 47)
        serif(31, -47, False)
    elif c == 'L':
        stem(-21)
        bar(-21, 35, -44, False)
    elif c == 'M':
        stem(-41, width=6)
        stem(37)
        stroke((-36, 45), (2, -38), width=13)
        stroke((-1, -40), (35, 42))
    elif c == 'N':
        stem(-32, width=6)
        stem(32, width=6, foot=False)
        stroke((-32, 44), (29, -43), width=14)
    elif c in 'OQ':
        round_letter()
        fill((0, 50), (30, 50, 46, 28, 46, 0), (46, -31, 28, -50, -1, -50),
             (-1, -44), (21, -44, 30, -23, 30, -6), (30, 26, 18, 44, 0, 44))
        if c == 'Q':
            fill((-12, -25), (9, -18, 26, -56, 47, -49), (46, -54),
                 (20, -67, 3, -35, -12, -30))
    elif c == 'S':
        fill((31, 19), (28, 49, -21, 53, -21, 26), (-21, 8, 37, 9, 37, -21),
             (37, -58, -11, -51, -28, -43), (-31, -48), (-35, -48),
             (-36, -18), (-31, -18), (-24, -51, 24, -50, 24, -27),
             (24, -7, -34, -9, -34, 23), (-34, 50, -6, 56, 28, 43),
             (30, 48), (34, 48), (36, 19))
    elif c == 'T':
        stem(0)
        bar(0, 39, 44, True)
        bar(-39, 0, 44, True, False)
        fill((-39, 47), (-42, 29), (-38, 29), (-30, 41), (-18, 47))
    elif c == 'U':
        stem(-32, -13, foot=False)
        stem(32, -13, width=6, foot=False)
        fill((-39, -12), (-39, -64, 36, -60, 35, -12), (29, -12),
             (29, -53, -25, -53, -25, -12))
    elif c == 'V':
        stroke((-34, 45), (2, -47), width=15)
        stroke((4, -46), (38, 44))
        serif(-34, 47)
        serif(38, 47, r=12)
    elif c == 'W':
        for x in (-45, -1):
            stroke((x, 43), (x+24, -44), width=12)
            stroke((x+24, -44), (x+48, 45))
            serif(x, 46, r=13)
        serif(46, 46, r=11)
    elif c == 'X':
        stroke((-32, 44), (32, -44), width=15)
        stroke((-34, -44), (34, 44))
        for x in (-32, 32):
            serif(x, 47)
            serif(x, -47, False)
    elif c == 'Y':
        stem(0, -47, -4, head=False)
        stroke((-36, 44), (-1, -7), width=14)
        stroke((0, -6), (36, 44))
        serif(-35, 47)
        serif(35, 47)
    elif c == 'Z':
        stroke((-31, -44), (33, 44), width=14)
        bar(-33, 38, -44, False)
        bar(-36, 38, 44, True, False)
        fill((-36, 47), (-39, 27), (-35, 27), (-28, 41), (-10, 47))
    else:
        raise ValueError(c)
    return p
