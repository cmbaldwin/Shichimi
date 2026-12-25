from lib import *
def S(p): return split_one(split_one(p, "arm"), "leg")
TOP = plank(14.5); FP = forearm_plank()
def hands_on(a, x=0.27): return plank(a, hands=(x, -0.69, 0.042))
def toes(x=0.10, y=0.70, z=0.0, pitch=62, **kw): return foot(x, y, z, kind="toe", pitch=pitch, pole=kw.pop("pole", (0, 0, -1)), **kw)
def tucked(x=0.11, y=0.14, z=0.17, pitch=55): return ankle_at(x, y, z, pitch=pitch, pole=(0.15, -1, 0.6))

# mountain climbers: a high plank that rises toward the head, hands under the shoulders, hips level. One knee drives in
# under the chest (foot off the floor) while the other leg stays long on its toes; they swap in a quick low hop.
base = plank(16, hands=(0.21, -0.69, 0.042)); base = plank(16, hands=(0.21, round(float(joints(base)["shL"].y), 3), 0.042))
# hips a touch higher than a straight line, trunk tipped to match, so the knee clears the floor without folding into the belly
base = dict(base, pel=(0, base["pel"][1], round(base["pel"][2] + 0.035, 3)), pitch=base["pitch"] + 8, spine=-2)
_sh = joints(base)["shL"]; base["arm"] = wrist(0.21, round(float(_sh.y) - 0.01, 3), 0.042, pole=(0.75, 1, 0.25), fingers=(0.1, -1, 0))
def drive(y=0.05, z=0.19): return ankle_at(0.11, y, z, pitch=42, pole=(0.25, -1, -0.5))
def swing(y, z): return ankle_at(0.1, y, z, pitch=55, pole=(0.05, -0.2, -1))
a = dict(S(base), legL=drive(), legR=S(base)["legR"])
mid = dict(S(base), pel=(0, base["pel"][1], base["pel"][2] + 0.015)); mid["legL"] = swing(0.48, 0.26); mid["legR"] = swing(0.55, 0.26)
save("mountain_climbers", 0.84, 80, alternate([(0, a), (0.27, mid)]), el=10, moving=True)

# holds: the body only breathes
save("plank", 3.0, 70, [(0, FP), (0.5, forearm_plank(6.3))], el=14)
save("buzz_saw_planks", 2.0, 80, [(0, P(forearm_plank(5.8), pel=(0, FP["pel"][1] - 0.07, FP["pel"][2]), leg=toes(y=0.62, pitch=72))), (0.5, P(forearm_plank(5.8), pel=(0, FP["pel"][1] + 0.07, FP["pel"][2]), leg=toes(y=0.76, pitch=50)))], el=14)
def rock(spin): 
    p = dict(S(FP), spin=spin, twist=-spin, pel=(0, FP["pel"][1], FP["pel"][2]))          # hips tip, shoulders stay level
    p["legL"] = dict(p["legL"], spin=spin); p["legR"] = dict(p["legR"], spin=-spin); return p
save("rainbow_plank", 3.0, 40, [(0, rock(0)), (0.25, rock(28)), (0.5, rock(0)), (0.75, rock(-28))], el=22)

# forearm <-> hands, one arm then the other
def updown(slug, tempo, az):
    low, high = S(forearm_plank(6)), S(hands_on(13.5))
    one = dict(S(plank(10)), roll=-6, armL=high["armL"], armR=low["armR"])
    save(slug, tempo, az, [(0, low), (0.14, one), (0.28, high), (0.42, high), (0.5, dict(low, pel=low["pel"])), (0.64, mirror(one)), (0.78, high), (0.92, high)], el=16)
updown("commando_plank", 4.4, 56)
updown("up_downs", 3.6, 38)

# shoulder taps
def tap():
    p = dict(S(TOP), roll=0); j = joints(p); w = j["shR"]
    p["armL"] = wrist(round(w.x + 0.03, 3), round(w.y - 0.06, 3), round(w.z - 0.09, 3), pole=(1, 0.2, -0.5), fingers=(-0.8, 0, 0.6), back=(0, -1, 0))
    return p
flat = dict(S(TOP), roll=0)
save("shoulder_taps", 2.6, 34, alternate([(0, flat), (0.2, tap()), (0.3, tap())]), el=18)

# jacks and hops from the plank
def jack(base, x, lift=0.0): 
    p = dict(S(base)); p["legL"] = p["legR"] = toes(x, 0.70, lift); return p
for slug, base in (("plank_jacks", TOP), ("elbow_plank_jacks", FP)):
    save(slug, 1.2, 26, [(0, jack(base, 0.07)), (0.25, jack(base, 0.22, 0.07)), (0.5, jack(base, 0.40)), (0.75, jack(base, 0.22, 0.07))], el=30, moving=True)
def shift(d, z=0.0): 
    p = dict(S(TOP)); p["legL"] = toes(0.07 + d, 0.70, z); p["legR"] = toes(0.07 - d, 0.70, z); p["pel"] = (d * 0.2, TOP["pel"][1], TOP["pel"][2] + z * 0.4); p["pitch"] = TOP["pitch"] + z * 70; return p
save("plank_with_side_jumps", 1.4, 22, [(0, shift(0.24)), (0.25, shift(0.0, 0.14)), (0.5, shift(-0.24)), (0.75, shift(0.0, 0.14))], el=30, moving=True)
def frog(p0):
    inn = dict(p0, pel=(0, -0.05, 0.42), pitch=80, neck=-24); inn["legL"] = inn["legR"] = tucked(x=0.24, y=0.10, z=0.11, pitch=25)
    air = dict(p0, pel=(0, p0["pel"][1], p0["pel"][2] + 0.08), pitch=p0["pitch"] + 13); air["legL"] = air["legR"] = tucked(x=0.18, y=0.42, z=0.30, pitch=60)
    return [(0, p0), (0.2, air), (0.4, inn), (0.55, inn), (0.75, air)]
save("plank_frog_jumps", 1.8, 66, frog(S(TOP)), el=16, moving=True)
one = dict(S(plank(14.5, hands=(0.13, -0.66, 0.042))), roll=0); j = joints(one); w = j["pelvis"] + Vector((-0.02, -0.04, 0.17))
one["armR"] = wrist(round(-w.x, 3), round(w.y, 3), round(w.z, 3), pole=(1, 0, 0.6), fingers=(-1, 0.2, 0), back=(0, 0, -1))
two = dict(S(TOP), roll=0)
kk = frog(one)
save("one_armed_plank_frog_jumps", 2.0, 40, [(0, two)] + [(round(0.12 + t * 0.86, 3), p) for t, p in kk], el=18, moving=True, two_sides=True)

# raises
def legup(base, z, y=0.74): 
    p = dict(S(base)); p["legL"] = ankle_at(0.11, y, z, pitch=80, pole=(0, 0, -1)); return p
save("plank_with_leg_lifts", 3.6, 66, alternate([(0, S(FP)), (0.2, legup(FP, 0.44)), (0.3, legup(FP, 0.44))]), el=14)
def opp():
    p = legup(TOP, 0.46, 0.72); j = joints(p); w = j["shL"]
    p["armR"] = wrist(round(-(j["shR"].x - 0.0), 3), round(j["shR"].y - 0.47, 3), round(j["shR"].z + 0.04, 3), pole=(1, 0, 0), fingers=(0, -1, 0), back=(0, 0, 1)); return p
save("plank_with_arm_and_leg_raises", 4.4, 66, alternate([(0, S(TOP)), (0.22, opp()), (0.34, opp())]), el=16)

# renegade rows
def row():
    p = dict(S(hands_on(14.5, 0.22)), roll=0, twist=10); p["legL"] = p["legR"] = toes(0.24)
    j = joints(p); w = j["shL"]
    p["armL"] = wrist(round(w.x + 0.05, 3), round(w.y + 0.14, 3), round(w.z - 0.14, 3), pole=(0.35, 0.6, 1), fingers=(0, -0.7, -0.7), back=(1, 0, 0)); return p
base = dict(S(hands_on(14.5, 0.22)), roll=0, twist=0); base["legL"] = base["legR"] = toes(0.24)
save("renegade_rows", 3.2, 48, alternate([(0, base), (0.2, row()), (0.3, row())]), el=16)

# walking the hands out from standing
STAND_B = S(P(pel=(0, 0.675, 0.945), pitch=3, neck=0, leg=foot(0.10, 0.672), arm=fk(4, 8, 14)))
STAND_B = arm_at(STAND_B)
def fold(hy_l, hy_r, pitch=118, y=0.80, z=0.80, lift=(0, 0)):
    p = dict(pel=(0, y, z), pitch=pitch, neck=-10, leg=foot(0.10, 0.672, pole=(0, -0.3, 1)))
    p = S(dict(p, arm=fk(0, 0, 0)))
    for k, hy, up in (("armL", hy_l, lift[0]), ("armR", hy_r, lift[1])):
        p[k] = wrist(0.24, hy, 0.042 + up, pole=(0.8, 0.6, 0.4), fingers=(0.05, -1, 0))
    return p
def walk_plank(a, toe_pitch=62):
    p = S(plank(a)); return p
T = S(plank(14.5)); L3 = S(plank(3.5))
def out_keys(push=False):
    w = [(0.06, fold(0.30, 0.30)), (0.13, fold(0.30, 0.02, 116, 0.60, 0.72)), (0.20, fold(-0.24, 0.02, 108, 0.38, 0.64)), (0.27, fold(-0.24, -0.66, 94, 0.16, 0.50))]
    return w
def walk(slug, middle, tempo=8.0):
    keys = [(0, STAND_B)] + out_keys() + middle + [(round(1 - t, 3), p) for t, p in reversed(out_keys())]
    save(slug, tempo, 70, keys, el=14, moving=True)
walk("hand_walkouts", [(0.36, T), (0.5, T), (0.64, T)], 6.4)
walk("inchworm", [(0.36, T), (0.45, L3), (0.53, L3), (0.62, T)], 7.6)
def far(a, hy): 
    p = S(plank(a, hands=(0.25, hy, 0.042))); return p
def step_far(l, r, a=11): 
    p = S(plank(a)); p["armL"] = dict(p["armL"], at=(0.25, l, 0.042)); p["armR"] = dict(p["armR"], at=(0.25, r, 0.042)); return p
save("plank_walkouts", 4.6, 66, [(0, T), (0.13, step_far(-0.86, -0.69, 13)), (0.26, step_far(-0.86, -0.90, 10)), (0.4, far(9, -0.92)), (0.55, far(9, -0.92)), (0.68, step_far(-0.69, -0.90, 10)), (0.83, step_far(-0.69, -0.69, 13))], el=16, moving=True)

# bear crawl in place: knees hover
def bear(a, b):
    p = dict(pel=(0, 0.16, 0.51), pitch=93, neck=-20)
    p = S(dict(p, arm=fk(0, 0, 0), leg=foot()))
    for k, up, y in (("armL", a, -0.34), ("armR", b, -0.34)):
        p[k] = wrist(0.22, y - (0.05 if up else 0), 0.042 + 0.08 * up, pole=(0.5, 1, 0), fingers=(0.05, -1, 0))
    p["legL"] = toes(0.12, 0.58 - 0.10 * b, 0.07 * b, 60, pole=(0.05, -1, -0.3)); p["legR"] = toes(0.12, 0.58 - 0.10 * a, 0.07 * a, 60, pole=(0.05, -1, -0.3)); return p
save("bear_crawls", 1.6, 55, [(0, bear(0, 0)), (0.25, bear(1, 0)), (0.5, bear(0, 0)), (0.75, bear(0, 1))], el=18, moving=True)
