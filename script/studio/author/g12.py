from lib import *
def S(p): return split_one(split_one(p, "arm"), "leg")
def W(w, side="L", **kw):
    sx = 1 if side == "L" else -1; return wrist(round(w.x * sx, 3), round(w.y, 3), round(w.z, 3), **kw)

# ---------- lying on the left side (head toward -y, chest toward -x) ----------
def lying(up=0, legs=((0, 0, 4), (0, 0, 4)), top="hip", bottom="head", z=0.19):
    """up: degrees the shoulders lift; legs: (bottom, top) as (hip flex, abduct up, knee); left leg is the bottom one."""
    (bf, ba, bk), (tf, ta, tk) = legs
    p = S(dict(pel=(0, 0.1, z), pitch=89, spine=-13 - up, spin=-90, neck=-4 - up * 0.3, arm=fk(0, 0, 0), leg=foot()))
    # the bottom leg's "outward" points at the floor
    p["legL"] = leg_to(p, "L", bf, -ba, bk, pole=(0.0, -0.2, 0.0) if False else (-1, 0, 0.05))
    p["legR"] = leg_to(p, "R", tf, ta, tk, pole=(1, 0, 0.05))
    j = joints(p); sh, hd, hip = j["shL"], j["Head"], j["hipR"]
    if bottom == "head": p["armL"] = W(Vector((hd.x - 0.02, hd.y - 0.04, 0.07)), pole=(0.3, -1, 0.7), fingers=(-0.3, 1, 0), back=(0, 0, -1))
    else: p["armL"] = W(Vector((sh.x - 0.42, sh.y + 0.1, 0.045)), pole=(0, 1, 0.3), fingers=(-1, -0.2, 0), back=(0, 0, 1))
    if top == "hip": p["armR"] = W(hip + Vector((-0.07, -0.02, 0.1)), "R", pole=(0, 0.3, 1), fingers=(-0.3, 1, -0.3), back=(0, 0, 1))
    elif top == "front": p["armR"] = W(Vector((sh.x - 0.26, sh.y + 0.14, 0.045)), "R", pole=(1, 0.4, 0.4), fingers=(-0.5, -1, 0), back=(0, 0, 1))
    elif top == "head": p["armR"] = W(hd + Vector((0.02, 0.02, 0.1)), "R", pole=(0, 0.2, 1), fingers=(-0.5, -0.4, -0.5), back=(0, 0, 1))
    return p

# clamshells: feet stay together while the top knee opens
closed = lying(legs=((45, 0, 92), (45, -4, 92)), z=0.18)
opened = S(dict(closed)); ankle = dict(opened["legR"]); ankle["pole"] = (-0.45, -1, 0.1)
closed["legR"] = dict(closed["legR"], pole=(1.0, -0.2, -0.05)); opened["legR"] = dict(ankle, pole=(0.6, -0.2, 1.0))
save("clamshells", 2.6, -100, [(0, closed), (0.42, opened), (0.56, opened), (0.95, closed)], el=30)

# inner thigh lifts: the top leg steps over in front, the bottom leg lifts
def inner(up):
    p = lying(legs=((4, -up, 4), (70, 6, 96)), top="front")           # top foot planted in front
    p["legR"] = ankle_at(0.3, 0.44, 0.08, turn=90, pole=(0.3, -0.1, 1))
    return p
save("inner_thigh_lifts", 2.2, -112, [(0, inner(0)), (0.42, inner(20)), (0.56, inner(20)), (0.95, inner(0))], el=28)

# jackknife and V: trunk and legs close sideways
flat = lying(up=4, legs=((8, 3, 4), (8, 6, 4)), top="head")
fold = lying(up=30, legs=((10, -24, 4), (10, 34, 4)), top="head")
save("side_jackknives", 2.6, -100, [(0, flat), (0.42, fold), (0.56, fold), (0.95, flat)], el=28)
v0 = lying(up=4, legs=((14, 2, 4), (14, 6, 4)), top="up", bottom="floor")
def vee(up, lift):
    p = lying(up=up, legs=((18, -lift, 4), (18, lift + 8, 4)), top="up", bottom="floor"); j = joints(p)
    d = j["ankleR"] - j["shR"]; p["armR"] = W(j["shR"] + d.normalized() * min(0.48, d.length), "R", pole=(0, 0.3, 1), fingers=(0, 1, 0.3), back=(0, 0, 1)); return p
save("side_v_s", 2.6, -100, [(0, vee(4, 2)), (0.42, vee(32, 28)), (0.56, vee(32, 28)), (0.95, vee(4, 2))], el=28)

# knee tucks: both knees come up to the top elbow
save("side_knee_tucks", 2.6, -104, [(0, lying(up=6, legs=((16, 0, 14), (16, 8, 14)), top="head")),
     (0.42, lying(up=30, legs=((96, 4, 104), (96, 6, 104)), top="head")), (0.56, lying(up=30, legs=((96, 4, 104), (96, 6, 104)), top="head")),
     (0.95, lying(up=6, legs=((16, 0, 14), (16, 8, 14)), top="head"))], el=30)

# side push-up: the top hand presses the trunk up off the floor
def press(up): 
    p = lying(up=up, legs=((30, 0, 40), (40, 4, 40)), top="front", bottom="head")
    j = joints(p); p["armL"] = W(j["shR"] + Vector((-0.14, 0.14, -0.2)), pole=(1, 0.2, -0.2), fingers=(0, 1, 0.3), back=(-1, 0, 0)); return p
lo, hi = press(3), press(27)
for k in ("at",): hi["armR"] = dict(hi["armR"], at=lo["armR"]["at"])
save("side_push_ups", 2.6, -108, [(0, lo), (0.42, hi), (0.56, hi), (0.95, lo)], el=22)

# ---------- side planks on the forearm ----------
def fplank(a=19, top="hip", hips=0.0, legL=None, legR=None):
    p = S(side_plank(a, "hip", hip_drop=hips)); p["spine"] = -hips * 118                  # hips sag, shoulders stay
    j = joints(p); sh = j["shL"]
    p["armL"] = W(Vector((sh.x - 0.235, sh.y - 0.02, 0.042)), pole=(0.05, 0.1, -1), fingers=(-1, -0.1, 0), back=(0, 0, 1))
    if top == "up": p["armR"] = W(j["shR"] + Vector((0, 0, 0.485)), "R", pole=(0, 1, 0), fingers=(0, 0, 1), back=(1, 0, 0))
    elif top == "hip": p["armR"] = W(j["hipR"] + Vector((-0.07, -0.02, 0.09)), "R", pole=(0, 0.5, 1), fingers=(0, 1, -0.4), back=(0, 0, 1))
    elif top == "head": p["armR"] = W(j["Head"] + Vector((0.02, 0.02, 0.1)), "R", pole=(0, 0.3, 1), fingers=(-0.5, -0.4, -0.5), back=(0, 0, 1))
    return p
save("side_plank", 3.2, -104, [(0, fplank(19, "up")), (0.5, fplank(19.6, "up"))], el=14)
save("side_bridges", 2.6, -104, [(0, fplank(19, "hip", 0.13)), (0.42, fplank(19, "hip", -0.04)), (0.56, fplank(19, "hip", -0.04)), (0.95, fplank(19, "hip", 0.13))], el=14)

def top_leg(p, flex, abd, knee, **kw):
    q = dict(p); q["legR"] = leg_to(q, "R", flex, abd, knee, pole=kw.get("pole", (1, 0, 0.05))); return q
base = fplank(19, "head")
straight_top = top_leg(base, 0, 3, 4)
tucked = top_leg(fplank(19, "head"), 96, 6, 112, pole=(0.6, -1, 0.3))
tucked["armR"] = W(joints(tucked)["kneeR"] + Vector((0.02, -0.05, 0.14)), "R", pole=(0, 0.3, 1), fingers=(-0.3, 0.6, -0.5), back=(0, 0, 1))
def side_hold(slug, a, b, tempo=2.6, **kw): save(slug, tempo, -76, [(0, a), (0.42, b), (0.56, b), (0.95, a)], el=18, **kw)
side_hold("side_plank_crunches", straight_top, tucked)
up_arm = top_leg(fplank(19, "up"), 0, 3, 4)
knee_in = fplank(19, "up"); knee_in["legR"] = ankle_at(0.2, 0.06, 0.43, pitch=75, spin=90, pole=(1, -0.6, 0))
side_hold("side_plank_with_knee_pulls", up_arm, knee_in)
side_hold("side_knee_lifts", top_leg(fplank(19, "hip"), 4, 4, 8), top_leg(fplank(19, "hip"), 64, 34, 100, pole=(1, -0.6, 0.3)), 2.2)
side_hold("side_plank_with_leg_lifts", top_leg(fplank(19, "up"), 0, 3, 4), top_leg(fplank(19, "up"), 0, 34, 4))
under = fplank(19, "hip"); under["twist"] = 40; j = joints(under); under["armR"] = W(Vector((j["shL"].x + 0.04, j["shL"].y + 0.16, 0.3)), "R", pole=(0, 0.4, 1), fingers=(1, 0.2, -0.2), back=(0, 0, 1))
over = dict(fplank(19, "up"), twist=0)
side_hold("side_plank_with_reach_under", over, under, 3.0)

# ---------- standing ----------
stand = S(P(pel=(0, 0.043, 0.94), pitch=3, roll=0, neck=0, leg=foot(0.1), arm=fk(0, 0, 0)))
def hips_on(p):
    j = joints(p)
    for side, sx in (("L", 1), ("R", -1)):
        w = j["pelvis"] + Vector((sx * 0.175, -0.01, 0.09)); p = dict(p); p["arm" + side] = W(w, side, pole=(1, 0.5, 0), fingers=(-0.3, -0.7, -0.6), back=(1, 0, 0.3))
    return p
def side_up(abd, roll, fz=None):
    p = S(dict(pel=(-0.06 if abd else 0, 0.043, 0.94), pitch=3, roll=roll, neck=0, arm=fk(0, 0, 0), legR=foot(0.07), legL=foot(0.1)))
    if abd: p["legL"] = leg_to(p, "L", 0, abd, 4)
    return hips_on(p)
rest = side_up(0, 0)
save("side_leg_raises", 2.6, 8, [(0, rest), (0.4, side_up(44, -8)), (0.56, side_up(44, -8)), (0.93, rest)], two_sides=True)
save("side_leg_lifts", 1.8, 16, [(0, rest), (0.45, side_up(34, -5)), (0.6, side_up(34, -5))], two_sides=True)
