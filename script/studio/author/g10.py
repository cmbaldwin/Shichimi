from lib import *
def S(p): return split_one(split_one(p, "arm"), "leg")
BENT = foot(0.13, -0.48, 0.0, pole=(0.05, -0.2, 1))
def back(spine=0, neck=4, twist=0, spin=0, arm=None, leg=None, y=-0.06):
    """lying on the back; twist turns the shoulders, spin tips the hips (and legs)."""
    return S(dict(SUP, pel=(0, y, 0.16), spine=spine, neck=neck, twist=twist, spin=spin, arm=arm or wrist(0.29, -0.01, 0.045, pole=(1, 0.2, 0.3), fingers=(0, -1, 0)), leg=leg or BENT))
def legs(p, L=None, R=None):
    """L/R: (hip flex, abduct, knee) from the pelvis, or None to keep."""
    q = dict(p)
    for side, spec in (("L", L), ("R", R)):
        if spec: q["leg" + side] = leg_to(q, side, *spec)
    return q
def head(p): return S(behind_head(p))
def hand_to(p, side, w, pole=(1, 0.2, 0), fingers=(0, -0.7, 0.7), back_=(0, 0.6, 0.8)):
    sh = joints(p)["sh" + side]; d = w - sh
    if d.length > 0.485: w = sh + d.normalized() * 0.485
    sx = 1 if side == "L" else -1
    p = dict(p); p["arm" + side] = wrist(round(w.x * sx, 3), round(w.y, 3), round(w.z, 3), pole=pole, fingers=fingers, back=back_); return p
def arms_fk(p, a): 
    q = dict(p); q.pop("armL"); q.pop("armR"); q["arm"] = fk(*a); return arm_at(q)

# crunches
lo, hi = head(back(2, 4)), head(back(38, 16))
save("crunch", 2.6, 68, [(0, lo), (0.42, hi), (0.56, hi), (0.95, lo)], el=18)
e_lo, e_hi = head(legs(back(2, 4), (90, 4, 90), (90, 4, 90))), head(legs(back(40, 16), (96, 4, 92), (96, 4, 92)))
save("elevated_crunches", 2.6, 68, [(0, e_lo), (0.42, e_hi), (0.56, e_hi), (0.95, e_lo)], el=18)
def tw(d): return head(legs(back(36, 14, d), (90, 4, 90), (90, 4, 90)))
save("twisting_crunches", 4.0, 40, alternate([(0, head(legs(back(4, 5), (90, 4, 90), (90, 4, 90)))), (0.2, tw(32)), (0.32, tw(32))]), el=24)
def bike(d): 
    a, b = (112, 4, 118), (41, 6, 6)
    return head(legs(back(34, 14, d), a if d > 0 else b, b if d > 0 else a))
save("bicycle_crunch", 2.2, 56, [(0, bike(-30)), (0.5, bike(30))], el=22)
def out(): return head(legs(back(14, 10), (40, 4, 8), (40, 4, 8)))
def tuck(): return head(legs(back(36, 16), (104, 4, 108), (104, 4, 108)))
save("crunch_kicks", 2.4, 70, [(0, out()), (0.4, tuck()), (0.55, tuck()), (0.95, out())], el=18)

# legs up
def vert(hip, spine=0, pel_up=0.0):
    p = back(spine, 6)
    p["pel"] = (0, -0.06, 0.16 + pel_up); p["pitch"] = -90 + hip; return legs(p, (90 + hip * 0.2, 3, 6), (90 + hip * 0.2, 3, 6))
save("butt_ups", 2.4, 74, [(0, vert(0)), (0.4, vert(-14, 0, 0.12)), (0.55, vert(-14, 0, 0.12)), (0.95, vert(0))], el=14)
def tip(d, flex=88, knee=6): return legs(back(0, 5, -d, d), (flex, 4, knee), (flex, 4, knee))
save("windshield_wipers", 3.4, 14, [(0, tip(0)), (0.25, tip(46)), (0.5, tip(0)), (0.75, tip(-46))], el=30)
save("pendulum_swings", 2.6, 8, [(0, tip(32, 66)), (0.25, tip(0, 92)), (0.5, tip(-32, 66)), (0.75, tip(0, 92))], el=30)
save("bent_leg_twists", 3.6, 16, [(0, tip(0, 92, 92)), (0.25, tip(48, 92, 92)), (0.5, tip(0, 92, 92)), (0.75, tip(-48, 92, 92))], el=30)

# low legs
def low(l, r, abd=4, spine=18, neck=14, al=None): return legs(back(spine, neck), (l, abd, 4), (r, abd, 4))
save("flutter_kicks", 0.9, 74, [(0, low(34, 14)), (0.5, low(14, 34))], el=16)
save("skipping_scissor_kicks", 1.4, 70, alternate([(0, low(38, 14)), (0.18, low(22, 24)), (0.3, low(34, 18))]), el=16)
def cross(d, z): 
    p = low(20, 20, spine=18)
    p["legL"] = leg_to(p, "L", 22 + z, d, 4); p["legR"] = leg_to(p, "R", 22 - z, d, 4); return p
save("scissor_kicks", 1.4, 40, [(0, cross(14, 0)), (0.25, cross(-4, 7)), (0.5, cross(14, 0)), (0.75, cross(-4, -7))], el=30)
save("six_inch_hold", 3.0, 74, [(0, low(13, 13, spine=12)), (0.5, low(15, 15, spine=14))], el=14)

# dead bug and beetle
def bug(spine=0, neck=6):
    p = legs(back(spine, neck), (90, 5, 90), (90, 5, 90)); j = joints(p)
    for side in "LR": p = hand_to(p, side, j["sh" + side] + Vector((0, 0, 0.48)), pole=(1, 0.3, -0.2), fingers=(0, 0.2, 1), back_=(0, 1, 0))
    return p
def bug_out(spine=0, neck=6):
    p = bug(spine, neck); p["legR"] = leg_to(p, "R", 16, 4, 6)
    j = joints(p); return hand_to(p, "L", j["shL"] + Vector((0.02, 0.48, 0.02)), pole=(1, 0, 0), fingers=(0, 1, 0), back_=(0, 0, -1))
save("dead_bug", 5.0, 52, alternate([(0, bug()), (0.2, bug_out()), (0.32, bug_out())]), el=22)
def beetle():
    p = legs(back(26, 14, 18), (114, 8, 112), (30, 6, 8)); j = joints(p)
    p = hand_to(p, "R", j["kneeL"] + Vector((-0.02, 0, 0.04)))
    return hand_to(p, "L", joints(p)["shL"] + Vector((0.1, 0.46, 0.06)), pole=(1, 0, 0), fingers=(0, 1, 0), back_=(0, 0, -1))
save("beetle", 4.4, 46, alternate([(0, bug(20, 12)), (0.22, beetle()), (0.34, beetle())]), el=24)

# heel touches: small curl, reach down one side then the other
def heels(side):
    p = back(30, 14, 16 if side == "L" else -16, leg=foot(0.19, -0.42, 0.0, pole=(0.2, -0.2, 1)))
    j = joints(p); other = "R" if side == "L" else "L"
    p = hand_to(p, side, j["ankle" + side] + Vector((0.07 if side == "L" else -0.07, 0, 0.03)), fingers=(0, -1, -0.1), back_=(1, 0, 0))
    return hand_to(p, other, joints(p)["sh" + other] + Vector((-0.12 if other == "R" else 0.12, -0.4, -0.06)), fingers=(0, -1, 0), back_=(0, 0, 1))
save("alternate_heel_touches", 2.2, 24, [(0, heels("L")), (0.5, heels("R"))], el=34)

# v shapes
def vee(pitch, spine, flex, knee, reach):
    p = S(dict(SUP, pel=(0, -0.06, 0.16), pitch=pitch, spine=spine, neck=8, arm=fk(0, 0, 0), leg=BENT))
    p = legs(p, (flex, 4, knee), (flex, 4, knee)); j = joints(p)
    for side in "LR": p = hand_to(p, side, reach(j, side), pole=(1, 0, -0.2), fingers=(0, -0.8, 0.5), back_=(0, 0.3, 1))
    return p
flat = vee(-90, 0, 4, 4, lambda j, s: j["sh" + s] + Vector((0, 0.48, 0.0)))
up = vee(-52, 16, 94, 4, lambda j, s: j["ankle" + s])
save("v_sit_ups", 3.0, 76, [(0, flat), (0.42, up), (0.56, up), (0.95, flat)], el=12)
hold = vee(-42, 4, 88, 8, lambda j, s: j["sh" + s] + Vector((0.02 if s == "L" else -0.02, -0.46, -0.08)))
save("boat", 3.0, 76, [(0, hold), (0.5, vee(-44, 4, 90, 8, lambda j, s: j["sh" + s] + Vector((0.02 if s == "L" else -0.02, -0.46, -0.06))))], el=12)

# knees to chest, seated on the back edge of the hips
def pull(flex, knee, spine, neck):
    p = legs(back(spine, neck), (flex, 4, knee), (flex, 4, knee)); j = joints(p)
    for side in "LR": p = hand_to(p, side, j["knee" + side] + Vector((0.04 if side == "L" else -0.04, 0.06, 0.03)), pole=(1, 0.1, 0.1))
    return p
save("knee_pull_ins", 2.4, 70, [(0, pull(48, 14, 14, 10)), (0.42, pull(118, 126, 30, 16)), (0.56, pull(118, 126, 30, 16)), (0.95, pull(48, 14, 14, 10))], el=18)

# stutter steps: two quick beats each side, low legs
def st(l, r): return low(l, r, spine=20)
save("stutter_steps", 2.0, 70, alternate([(0, st(18, 18)), (0.1, st(36, 18)), (0.19, st(24, 18)), (0.28, st(40, 18)), (0.42, st(20, 18))]), el=16)
def stp(l, r, side):
    p = st(l, r); j = joints(p)
    for k in "LR": p = hand_to(p, k, j["knee" + side] + Vector((0.03 if k == "L" else -0.03, 0, 0.05)))
    return p
save("stutter_step_pulls", 3.0, 56, alternate([(0, stp(30, 30, "L")), (0.14, stp(72, 14, "L")), (0.24, stp(58, 16, "L")), (0.34, stp(80, 14, "L"))]), el=22)

# one leg bridge hold
def one(b):
    p = S(bridge(b)); p["legL"] = leg_to(p, "L", 6, 2, 4); return p
two = S(bridge(2))
save("one_legged_bridge_pose", 4.4, 60, [(0, two), (0.2, S(bridge(26))), (0.36, one(26)), (0.66, one(27)), (0.82, S(bridge(26)))], el=16)

# face down, arms in a T
def t(up, abd_flex): 
    p = prone((92, 92, 8), up, -2, 4, 4); return S(p)
def tee(up, z):
    p = S(prone((150, 20, 10), up, -2, 4, 4)); j = joints(p)
    for side, sx in (("L", 1), ("R", -1)): p = hand_to(p, side, j["sh" + side] + Vector((sx * 0.48, 0.0, z)), pole=(0, 1, 0.3), fingers=(sx, 0, 0) and (1, 0, 0), back_=(0, 0, 1))
    return p
save("t_raises", 2.8, 30, [(0, tee(8, -0.09)), (0.42, tee(16, 0.08)), (0.58, tee(16, 0.08)), (0.95, tee(8, -0.09))], el=30)

# seated and standing
legs_x = dict(legL=foot(-0.13, -0.36, 0.02, turn=-55, pole=(1.0, -0.15, 0.1)), legR=foot(-0.13, -0.24, 0.02, turn=-55, pole=(1.0, -0.15, 0.1)))
def bend(d):
    p = dict(pel=(0, 0.02, 0.135), pitch=0, neck=0, roll=d, arm=fk(0, 0, 0), **legs_x); j = joints(p)
    up_, down = ("R", "L") if d > 0 else ("L", "R"); s = 1 if up_ == "L" else -1
    p = S(p)
    p = hand_to(p, up_, j["sh" + up_] + Vector((-s * 0.2, 0, 0.44)), pole=(1, 0, 0), fingers=(-1, 0, 0.3), back_=(0, 1, 0))
    return hand_to(p, down, Vector((-s * 0.42, -0.02, 0.05)), pole=(0.6, 0.6, 0.3), fingers=(1, 0, 0), back_=(0, 0, 1))
mid = arm_at(S(dict(pel=(0, 0.02, 0.135), pitch=0, neck=0, roll=0, arm=fk(10, 40, 30), **legs_x)))
save("seated_oblique_bends", 6.0, 10, alternate([(0, mid), (0.2, bend(22)), (0.32, bend(22))]), el=18)

stand = P(pel=(0, 0.043, 0.93), pitch=3, leg=foot(0.14, turn=8), arm=fk(0, 0, 0))
top = behind_head(P(stand, neck=0)); 
def hinge(p): return behind_head(P(pel=(0, 0.20, 0.85), pitch=p, neck=-p * 0.35, leg=foot(0.14, turn=8), arm=fk(0, 0, 0)))
save("good_mornings", 3.2, 76, [(0, top), (0.42, hinge(72)), (0.56, hinge(72)), (0.95, top)])
def engine(d):
    side, sx = ("L", 1) if d < 0 else ("R", -1)
    p = P(pel=(-0.05 * sx, 0.05, 0.92), pitch=10, spine=14, neck=-4, twist=d, leg=foot(0.1), arm=fk(0, 0, 0))
    p = split_one(p, "leg"); p["leg" + side] = leg_to(p, side, 96, 4, 106)
    return behind_head(p)
ready = S(behind_head(P(pel=(0, 0.043, 0.93), pitch=3, twist=0, spine=0, leg=foot(0.1), arm=fk(0, 0, 0))))
save("steam_engine", 2.4, 36, alternate([(0, ready), (0.25, S(engine(-30)))]))
wide_f = foot(0.36, turn=18, pole=(0.3, -1, 0.1))
tee_s = P(pel=(0, 0.06, 0.87), pitch=4, twist=0, neck=0, leg=wide_f, arm=fk(0, 92, 8))
def mill(d):
    hand = "R" if d > 0 else "L"; other = "L" if d > 0 else "R"
    p = S(P(pel=(0, 0.20, 0.82), pitch=72, twist=d, neck=-16, leg=wide_f, arm=fk(0, 0, 0))); j = joints(p)
    p = hand_to(p, hand, j["ankle" + other] + Vector((0, -0.05, 0.08)), fingers=(0, -0.3, -1), back_=(0, -1, 0))
    return hand_to(p, other, joints(p)["sh" + other] + Vector((0, 0.06, 0.48)), pole=(1, 0, 0), fingers=(0, 0, 1), back_=(0, 1, 0))
T = arm_at(S(tee_s))
save("wind_mill", 4.4, 14, alternate([(0, T), (0.2, mill(42)), (0.3, mill(42))]))

# genie sit: from kneeling, lean the straight trunk back and come up again
def genie(z, y, pitch): 
    p = kneel(pel=(0, y, z), pitch=pitch, neck=-pitch * 0.5, arm=fk(0, 0, 0)); return chest(p)
save("genie_sit", 3.6, 76, [(0, genie(0.535, 0.0, 2)), (0.42, genie(0.50, 0.14, -28)), (0.58, genie(0.50, 0.14, -28)), (0.95, genie(0.535, 0.0, 2))])

# hands and knees
def q(): return S(dict(QUAD, twist=0))
def rot(open_):
    p = q(); p["twist"] = 52 if open_ else -30
    j = joints(p); h = j["Head"]
    w = Vector((h.x + 0.09, h.y + 0.02, h.z + 0.05))
    R = frame_of(p)
    return hand_to(p, "L", w, pole=(1, 0, 0.6 if open_ else -0.6), fingers=(-1, 0, 0.2), back_=(0, 0.3, 1))
save("back_rotations", 3.2, 30, [(0, rot(False)), (0.45, rot(True)), (0.58, rot(True)), (0.95, rot(False))], el=16, two_sides=True)
def nose(): 
    p = dict(q(), spine=24, neck=14); p["legL"] = leg_to(p, "L", 104, 4, 124, pole=(0.1, -1, 0.3)); return p
def kickb():
    p = dict(q(), spine=-6, neck=-24); p["legL"] = leg_to(p, "L", -8, 3, 8, pitch=80); return p
base = dict(q(), spine=0)
save("knee_to_nose", 4.4, 72, alternate([(0, base), (0.14, nose()), (0.22, nose()), (0.36, kickb()), (0.42, kickb())]), el=14)

# swipers: from a plank one hand sweeps under the body to the other side
def swipe(out_):
    p = S(plank(14.5)); p["twist"] = 0 if not out_ else 30; p["legL"] = p["legR"] = foot(0.24, 0.70, 0.0, kind="toe", pitch=62, pole=(0, 0, -1))
    if out_:
        j = joints(p); p = hand_to(p, "L", Vector((-0.28, j["shL"].y + 0.08, 0.1)), pole=(0.5, 0.3, 1), fingers=(-1, 0, 0), back_=(0, 0, 1))
    return p
save("swipers", 3.6, 30, alternate([(0, swipe(False)), (0.2, swipe(True)), (0.3, swipe(True))]), el=22)
