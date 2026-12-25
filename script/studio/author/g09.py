from lib import *
def S(p): return split_one(split_one(p, "arm"), "leg")
# hands and knees
def quad(): return S(dict(QUAD))
def reach(p, side):                                  # one arm straight ahead
    j = joints(p); sh = j["sh" + side]; sx = 1 if side == "L" else -1
    p = dict(p); p["arm" + side] = wrist(round(sh.x * sx, 3), round(sh.y - 0.48, 3), round(sh.z + 0.03, 3), pole=(1, 0, -0.4), fingers=(0, -1, 0), back=(0, 0, 1)); return p
def extend(p, side, flex, abd, knee, pitch=None):
    kw = {} if pitch is None else {"pitch": pitch}
    p = dict(p); p["leg" + side] = leg_to(p, side, flex, abd, knee, **kw); return p
def bd(): return reach(extend(quad(), "R", -2, 2, 6, pitch=80), "L")
save("bird_dog", 5.2, 68, alternate([(0, quad()), (0.2, bd()), (0.34, bd())]), el=14)
def kick(): return extend(quad(), "L", -12, 4, 92)
save("donkey_kicks", 2.6, 72, [(0, quad()), (0.4, kick()), (0.55, kick()), (0.95, quad())], el=14, two_sides=True)
def hydrant(): 
    p = quad(); p["legL"] = leg_to(p, "L", 78, 62, 100, pole=(1, -0.2, 0.3)); return p
save("fire_hydrants", 2.6, 24, [(0, quad()), (0.4, hydrant()), (0.55, hydrant()), (0.95, quad())], el=18, two_sides=True)

# face down
def pr(arm=(178, 16, 10), up=0, flex=-2, abd=4, knee=4): return S(prone(arm, up, flex, abd, knee))
flat, lifted = pr(up=2, flex=-1), pr(arm=(196, 18, 10), up=18, flex=-14)
save("superman", 3.4, 66, [(0, flat), (0.4, lifted), (0.6, lifted), (0.95, flat)], el=16)
save("superman_hold", 3.0, 66, [(0, lifted), (0.5, pr(arm=(197, 19, 10), up=19, flex=-15))], el=16)
a, b = pr(up=10, flex=-12), pr(up=10, flex=-12)
def swim(hi, lo):
    u, d = pr(arm=(195, 14, 10), up=13, flex=-17), pr(arm=(182, 16, 12), up=13, flex=-5)
    p = dict(u); p["armR"] = d["armR"]; p["legL"] = d["legL"]; return p
save("swimmer", 1.2, 62, alternate([(0, swim(1, 0)), (0.25, pr(arm=(188, 16, 10), up=13, flex=-11))]), el=18)
def wings(arm, abd): return pr(arm=arm, up=14, flex=-13, abd=abd)
save("fly_jacks", 1.8, 34, [(0, wings((192, 10, 10), 3)), (0.5, wings((110, 80, 14), 22))], el=30)

# face up on the hands
rv = reverse(23)
save("reverse_plank", 3.0, 72, [(0, rv), (0.5, reverse(24.5))], el=14)
def rleg(z_flex):
    p = S(reverse(23)); p["legL"] = leg_to(p, "L", z_flex, 2, 4); return p
save("reverse_plank_with_leg_raises", 3.2, 70, [(0, S(rv)), (0.3, rleg(30)), (0.55, rleg(34)), (0.9, S(rv))], el=14, two_sides=True)
def reach_toe():
    p = rleg(62); j = joints(p); w = j["ankleL"]
    sh = j["shR"]; w = sh + (w - sh).normalized() * 0.47
    p["armR"] = wrist(round(-w.x, 3), round(w.y, 3), round(w.z, 3), pole=(1, 0.3, -0.3), fingers=(-0.4, -0.9, 0), back=(0, 0, 1)); return p
save("supine_plank_reaches", 3.0, 52, [(0, S(rv)), (0.4, reach_toe()), (0.55, reach_toe()), (0.95, S(rv))], el=16, two_sides=True)
# reverse table top: knees bent, hips lift to level
def table(z, y, pitch):
    p = dict(pel=(0, y, z), pitch=pitch, neck=14, leg=foot(0.13, -0.52, 0.0, pole=(0.05, -0.3, 1)), arm=fk(0, 0, 0))
    p["arm"] = wrist(0.24, 0.50, 0.042, pole=(0.2, 1, 0), fingers=(0.2, -1, 0)); return p
save("table_tops", 2.8, 72, [(0, table(0.20, -0.02, -52)), (0.42, table(0.49, -0.04, -90)), (0.58, table(0.49, -0.04, -90)), (0.95, table(0.20, -0.02, -52))], el=14)

# on the back, shins level
def top_legs(p, flex=90, knee=90, abd=4):
    q = S(p)
    for side in "LR": q["leg" + side] = leg_to(q, side, flex, abd, knee)
    return q
def curl(spine, neck, arm, flex=90, knee=90, abd=4):
    base = dict(SUP, pel=(0, -0.06, 0.16), spine=spine, neck=neck, arm=arm, leg=foot(0.13, -0.5))
    return top_legs(base, flex, knee, abd)
hb = lambda s, n, **kw: S(behind_head(curl(s, n, fk(0, 0, 0), **kw)))
save("table_top_crunches", 2.6, 66, [(0, hb(2, 4)), (0.42, hb(36, 16)), (0.56, hb(36, 16)), (0.95, hb(2, 4))], el=18)
def toe_reach(s, n, flex, knee):
    p = curl(s, n, fk(0, 0, 0), flex, knee)
    j = joints(p); w = j["ankleL"]
    p["armL"] = p["armR"] = wrist(round(w.x, 3), round(w.y + 0.05, 3), round(w.z - 0.02, 3), pole=(1, 0.2, -0.3), fingers=(0, -0.7, 0.7), back=(0, 0.7, 0.7)); return p
def arms_up(s, n, flex, knee):
    p = curl(s, n, fk(0, 0, 0), flex, knee); j = joints(p); sh = j["shL"]
    p["armL"] = p["armR"] = wrist(round(sh.x, 3), round(sh.y - 0.03, 3), round(sh.z + 0.48, 3), pole=(1, 0.2, -0.3), fingers=(0, -0.3, 1), back=(0, 1, 0)); return p
save("table_top_toe_grabs", 2.8, 72, [(0, arms_up(3, 4, 92, 82)), (0.42, toe_reach(46, 18, 112, 34)), (0.56, toe_reach(46, 18, 112, 34)), (0.95, arms_up(3, 4, 92, 82))], el=16)
def vjack(spine, neck, flex, abd, arm_abd, lift):
    p = dict(SUP, pel=(0, -0.06, 0.16), spine=spine, neck=neck, arm=fk(lift, arm_abd, 10))
    q = S(p)
    for side in "LR": q["leg" + side] = leg_to(q, side, flex, abd, 6)
    return arm_at(q)
save("toe_touch_jacks", 2.6, 30, [(0, vjack(6, 6, 24, 5, 12, 160)), (0.42, vjack(44, 16, 74, 34, 46, 104)), (0.56, vjack(44, 16, 74, 34, 46, 104)), (0.95, vjack(6, 6, 24, 5, 12, 160))], el=30)

# sitting back on the hands, knees pull in and push out
def seat(flex, knee, lean):
    p = dict(pel=(0, -0.02, 0.145), pitch=-lean, spine=10, neck=8, arm=wrist(0.29, 0.30, 0.042, pole=(0.2, 1, 0), fingers=(0.4, -1, 0)), leg=foot(0.1, -0.6))
    q = S(p)
    for side in "LR": q["leg" + side] = leg_to(q, side, flex, 3, knee, lift=0.1, pole=(0.05, -0.2, 1))
    return q
save("in_and_outs", 2.2, 76, [(0, seat(54, 8, 46)), (0.5, seat(96, 112, 32))], el=14)
