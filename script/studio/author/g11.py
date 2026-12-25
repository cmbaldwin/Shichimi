from lib import *
def S(p): return split_one(split_one(p, "arm"), "leg")
def hand(p, side, w, pole=(1, 0.3, 0), fingers=(0, -1, 0), back=(0, 0, 1)):
    sh = joints(p)["sh" + side]; d = w - sh
    if d.length > 0.488: w = sh + d.normalized() * 0.488
    sx = 1 if side == "L" else -1
    p = S(p); p["arm" + side] = wrist(round(w.x * sx, 3), round(w.y, 3), round(w.z, 3), pole=pole, fingers=fingers, back=back); return p
def blank(**kw): return S(dict(arm=fk(0, 0, 0), leg=foot(), **kw)) if "leg" not in kw else S(dict(arm=fk(0, 0, 0), **kw))
def both_hands(p, fn, **kw):
    for side, sx in (("L", 1), ("R", -1)):
        p = hand(p, side, fn(joints(p), side, sx), **kw)
    return p
def hold(slug, a, b, az, tempo=4.0, el=12, **kw): save(slug, tempo, az, [(0, a), (0.5, b)], el=el, **kw)
stand = lambda **kw: S(P(dict(pel=(0, 0.043, 0.94), pitch=2, neck=0, leg=foot(0.13, turn=8), arm=fk(6, 10, 20)), **kw))

# cobra
def cobra(spine):
    p = blank(pel=(0, 0.1, 0.14), pitch=89, spine=spine, neck=spine * 0.2, leg=foot())
    for side in "LR": p["leg" + side] = leg_to(p, side, -2, 4, 4, pitch=80)
    return both_hands(p, lambda j, s, sx: Vector((sx * 0.27, j["sh" + s].y + 0.02, 0.042)), pole=(0.5, 1, 0.2))
hold("abdominal_stretch", cobra(-40), cobra(-47), 68)

# wide side lunge, hands on the floor in front
def add(x, z):
    p = blank(pel=(x, 0.16, z), pitch=46, neck=-30, leg=foot(), legL=None) if False else S(dict(pel=(x, 0.16, z), pitch=46, neck=-30, arm=fk(0, 0, 0),
              legL=foot(0.56, turn=14, pole=(0.45, -1, 0.1)), legR=foot(0.30, turn=4, pole=(0.0, -1, 0.1))))
    return both_hands(p, lambda j, s, sx: Vector((x + sx * 0.12, -0.28, 0.45)), fingers=(0, -0.6, -0.8))
hold("adductor_stretch", add(0.30, 0.56), add(0.33, 0.52), 14)

# bend and reach: up to the sky, then down between the feet
def reach_up():
    return S(P(stand(), pel=(0, 0.043, 0.945), pitch=-4, neck=-8, arm=fk(174, 14, 10), leg=foot(0.2, turn=10)))
def reach_down():
    p = blank(pel=(0, 0.26, 0.74), pitch=96, neck=-20, spine=10, leg=foot(0.2, turn=10, pole=(0.2, -1, 0.1)))
    return both_hands(p, lambda j, s, sx: Vector((sx * 0.08, 0.12, 0.10)), pole=(1, 0.2, 0.2), fingers=(0, 0.3, -1), back=(0, -1, 0))
save("bend_and_reach", 3.2, 64, [(0, arm_at(reach_up())), (0.42, reach_down()), (0.56, reach_down()), (0.95, arm_at(reach_up()))])

def open_arm(flex, abd, elbow, twist=0, lean=2, other=fk(8, 10, 24)):
    return S(P(stand(), pitch=lean, twist=twist, armL=fk(flex, abd, elbow), armR=other, arm=None))
hold("biceps_stretch", open_arm(-22, 76, 4, -8), open_arm(-30, 80, 4, -14), 34)
hold("chest_stretch", open_arm(-6, 92, 32, -14), open_arm(-14, 96, 30, -24), 24)

# calf stretch: long stride, back heel down
def calf(y, z):
    p = blank(pel=(0, y, z), pitch=16, neck=-10, leg=foot(), legL=None) if False else S(dict(pel=(0, y, z), pitch=18, neck=-10, arm=fk(0, 0, 0),
              legL=foot(0.11, 0.56, pole=(0.05, -1, 0.1)), legR=foot(0.11, -0.28, pole=(0.05, -1, 0.1))))
    return both_hands(p, lambda j, s, sx: j["kneeR"] + Vector((sx * 0.05, 0.02, 0.09)), fingers=(0, -0.5, -0.8), pole=(1, 0.5, 0))
hold("calf_stretch", calf(0.07, 0.83), calf(0.02, 0.79), 78)

# cat and cow
def cat(spine, neck): return dict(S(dict(QUAD)), spine=spine, neck=neck)
save("cat_and_cows", 4.6, 76, [(0, cat(22, 20)), (0.4, cat(-15, -34)), (0.55, cat(-15, -34)), (0.95, cat(22, 20))])

# figure four on the back
def glute(flex):
    p = S(dict(SUP, pel=(0, -0.06, 0.16), neck=8, arm=fk(0, 0, 0), leg=foot()))
    p["legR"] = leg_to(p, "R", flex, 4, 100)
    j = joints(p); mid = (j["hipR"] + j["kneeR"]) / 2
    p["legL"] = leg_to(p, "L", flex - 34, 34, 108, pole=(1, -0.2, 0.3))
    l = p["legL"]["at"]; p["legL"]["at"] = (round(-j["kneeR"].x, 3), round(j["kneeR"].y + 0.06, 3), round(j["kneeR"].z + 0.02, 3))
    for side, sx in (("L", 1), ("R", -1)): p = hand(p, side, mid + Vector((sx * 0.09, 0, -0.02)), pole=(1, 0, -0.2), fingers=(-1, 0, 0))
    return p
hold("glute_stretch", glute(86), glute(100), 62, el=20)

# seated reaches
def sit(pitch, spine, legL, legR, tx, neck=4):
    p = S(dict(pel=(0, 0.1, 0.14), pitch=pitch, spine=spine, neck=neck, arm=fk(0, 0, 0), legL=legL, legR=legR))
    return both_hands(p, lambda j, s, sx: tx(j, s, sx), pole=(1, 0.3, 0.2), fingers=(0, -1, -0.2))
straight = lambda x=0.13: foot(x, -0.78, 0.03, kind="heel", pitch=-78, pole=(0.05, -0.1, 1))
tucked = foot(-0.02, -0.34, 0.02, turn=-60, pole=(1.0, -0.2, 0.1))
toward = lambda dx: (lambda j, s, sx: j["ankleL"] + Vector((sx * 0.05 + dx, 0.06, 0.08)))
hold("hamstring_stretch", sit(26, 18, straight(), tucked, toward(0)), sit(34, 24, straight(), tucked, toward(0)), 70)
wide = foot(0.55, -0.56, 0.025, kind="heel", pitch=-70, turn=30, pole=(0.2, -0.1, 1))
hold("seated_leg_stretch", sit(24, 16, wide, wide, toward(0)), sit(32, 20, wide, wide, toward(0)), 26, el=22)
ahead = lambda j, s, sx: j["ankle" + s] + Vector((sx * 0.02, 0.07, 0.07))
rest = lambda j, s, sx: j["knee" + s] + Vector((sx * 0.04, 0, 0.12))
save("seated_spine_stretches", 5.0, 74, [(0, sit(0, 0, straight(), straight(), rest)), (0.42, sit(34, 30, straight(), straight(), ahead, 14)), (0.6, sit(34, 30, straight(), straight(), ahead, 14)), (0.95, sit(0, 0, straight(), straight(), rest))])

def across(y, lean):
    p = stand(spine=lean); j = joints(p); c = j["spine_03"]
    p["armL"] = wrist(round(c.x - 0.26, 3), round(c.y - y, 3), round(c.z + 0.09, 3), pole=(0.1, -1, -0.2), fingers=(-1, 0, 0), back=(0, -1, 0))
    p["armR"] = wrist(0.0, round(c.y - y - 0.07, 3), round(c.z + 0.07, 3), pole=(1, 0, -0.8), fingers=(-0.3, 0.1, 0.95), back=(0, -1, 0)); return p
hold("shoulder_stretch", across(0.22, 0), across(0.19, -2), 20)

def side_bend(d):
    p = stand(roll=d, leg=foot(0.19, turn=8))
    p = dict(p, pel=(-d * 0.004, 0.043, 0.93)); p["armR"] = fk(168 + d * 0.3, 24, 24); p["armL"] = fk(4, 12, 14); return p
hold("side_stretch", side_bend(17), side_bend(23), 6)

def tri(dx, lean):
    p = stand(roll=lean); j = joints(p); F = frame_of(p)
    head = j["Head"]
    p = hand(p, "L", head + Vector((0.02 - dx, 0.16, -0.04)), pole=(0.3, -0.2, 1), fingers=(-0.5, 0.2, -0.8), back=(0, 1, 0))
    e = joints(p)["elL"]
    return hand(p, "R", e + Vector((-0.05 - dx, -0.02, 0.0)), pole=(0.6, -1, 0), fingers=(1, 0.3, 0.3), back=(0, -1, 0))
hold("triceps_stretch", tri(0.0, 0), tri(0.04, -4), 24)

# with a chair
def chair_sit(flex, knee, lean):
    p = S(dict(pel=(0, 0.12, 0.575), pitch=-lean, spine=8, neck=8, arm=fk(0, 0, 0), leg=foot()))
    for side in "LR": p["leg" + side] = leg_to(p, side, flex, 3, knee, pole=(0.05, -0.3, 1))
    return both_hands(p, lambda j, s, sx: Vector((sx * 0.23, 0.10, 0.52)), pole=(0.3, 1, 0), fingers=(0.2, -1, 0))
save("chair_knee_pull_ins", 2.4, 76, [(0, chair_sit(62, 12, 22)), (0.42, chair_sit(112, 116, 18)), (0.56, chair_sit(112, 116, 18)), (0.95, chair_sit(62, 12, 22))], chair=[-0.06, 0.36])
feet = foot(0.17, -0.06, turn=10, pole=(0.28, -1, 0.1))
top = chest(P(pel=(0, -0.05, 0.945), pitch=3, neck=0, leg=feet, arm=fk(0, 0, 0)))
bottom = chest(P(pel=(0, 0.27, 0.585), pitch=36, neck=-24, leg=feet, arm=fk(0, 0, 0)))
save("chair_squats", 3.2, 70, [(0, top), (0.42, bottom), (0.56, bottom), (0.93, top)], chair=[0.17, 0.60])
def quad(f):
    p = S(dict(pel=(-0.05, 0.05, 0.93), pitch=6, neck=-2, arm=fk(0, 0, 0), legR=foot(0.08), legL=foot(0.1)))
    p["legL"] = leg_to(p, "L", -8, 3, f, pole=(0.05, -0.3, -1))
    p = hand(p, "R", Vector((-0.16, -0.36, 0.89)), pole=(1, 0.3, -0.5), fingers=(0, -1, -0.2))
    return hand(p, "L", joints(p)["ankleL"] + Vector((0.03, -0.03, 0.04)), pole=(1, 0.5, 0), fingers=(-0.5, 0.5, -0.5), back=(1, 0, 0))
hold("quadriceps_stretch", quad(122), quad(132), 76, chair=[-0.78, -0.34])

# against a wall
def wsit(z, y=0.30):
    p = S(dict(pel=(0, y, z), pitch=0, neck=0, arm=fk(0, 0, 0), leg=foot(0.15, y - 0.43, turn=4)))
    return both_hands(p, lambda j, s, sx: j["knee" + s] + Vector((sx * 0.02, 0.14, 0.09)), pole=(1, 0.5, 0), fingers=(0, -0.8, -0.5))
hold("wall_sit", wsit(0.53), wsit(0.52), 76, wall=0.44)
def one(z):
    p = wsit(z); p["legL"] = leg_to(p, "L", 90, 3, 6); return p
hold("single_legged_wall_sit", one(0.55), one(0.54), 70, wall=0.44)
def wpush(pitch, y, z):
    p = S(dict(pel=(0, y, z), pitch=pitch, neck=-pitch * 0.4, arm=fk(0, 0, 0), leg=toe(0.11, 0.42, pitch=24)))
    return both_hands(p, lambda j, s, sx: Vector((sx * 0.30, -0.585, 1.31)), pole=(1, 0.3, -0.7), fingers=(-0.1, 0, 1), back=(0, 1, 0))
a, b = wpush(14, 0.14, 0.95), wpush(26, -0.03, 0.91)
save("wall_push_ups", 2.6, 74, [(0, a), (0.42, b), (0.56, b), (0.95, a)], wall=-0.63, wall_side=-1)
