from lib import *
# burpees: stand, hands down, feet back, plank, feet in, jump
Y0 = -0.36; HX = 0.17
def S(p): return split_one(split_one(p, "arm"), "leg")
def A(p): return S(arm_at(p))
def flat(x=0.12, y=Y0, z=0.0, **kw): return foot(x, y, z, turn=6, pole=(0.25, -1, 0.1), **kw)
def up_toe(x=0.13, pitch=30, turn=6, knee=0.45): return toe(x, Y0, pitch=pitch, turn=turn, pole=(knee, -1, 0.1))
def toes(x=0.10, y=0.70, z=0.0, pitch=62): return foot(x, y, z, kind="toe", pitch=pitch, pole=(0, 0, -1))
def tucked(x=0.11, y=0.14, z=0.17, pitch=55): return ankle_at(x, y, z, pitch=pitch, pole=(0.15, -1, 0.6))
def stand(arm=fk(6, 10, 18), **kw): return A(P(dict(pel=(0, Y0 + 0.003, 0.945), pitch=2, neck=0, arm=arm, leg=flat()), **kw))
def hand(x=HX): return wrist(x, -0.69, 0.042, pole=(0.9, 0.5, 0.1), fingers=(0.1, -1, 0))
st = stand()
# squat low with the trunk tipped forward, so the hands rest flat on the floor just in front of the feet
crouch = S(P(dict(pel=(0, Y0 - 0.08, 0.46), pitch=76, spine=24, neck=-36, arm=hand(), leg=up_toe(0.16, turn=14, knee=0.5))))
pl = S(plank(14.5, hands=(HX, -0.69, 0.042))); low = S(plank(3.0, hands=(HX, -0.69, 0.042)))
hop = S(P(dict(pel=(0, -0.14, 0.53), pitch=86, spine=8, neck=-30, arm=pl["armL"], leg=toes(0.11, 0.24, 0.17, 45))))
hop["armR"] = hop["armL"]
off = stand(fk(100, 16, 30), pel=(0, Y0, 0.99), pitch=4, leg=up_toe(0.12, 40))
air = stand(fk(168, 14, 14), pel=(0, Y0, 1.17), leg=flat(0.12, Y0, 0.22, pitch=30))

# half way down and half way up: hips go back first, knees open, hands reach for the floor
dip = A(P(dict(pel=(0, Y0 + 0.02, 0.70), pitch=30, spine=16, neck=-16, arm=fk(48, 6, 24), leg=up_toe(0.15, 8, turn=12, knee=0.6))))
def down(): return [(0, st), (0.055, dip), (0.11, crouch), (0.18, hop), (0.25, pl)]
def up(o=off, a=air, c=crouch, h=hop): return [(0.52, h), (0.59, c), (0.70, o), (0.79, a), (0.89, o)]
def burpee(slug, tempo=3.4, az=62, middle=None, el=14, **kw):
    mid = middle or [(0.34, low), (0.43, pl)]
    save(slug, tempo, az, down() + mid + up(**kw), el=el, moving=True)

burpee("burpees")

# walking: one foot at a time, no jump, reach up at the top
step = S(P(dict(pel=(0, -0.13, 0.42), pitch=80, neck=-30, arm=pl["armL"], leg=up_toe())))
step["armR"] = step["armL"]; step["legL"] = toes(0.10, 0.70)
reach = stand(fk(172, 12, 10))
def lifted_step(k, y): q = dict(step); q["pel"] = (0, step["pel"][1], step["pel"][2] + 0.035); q["legL"] = toes(0.10, y, 0.12, 45); return q
save("walking_burpees", 4.4, 62, [(0, st), (0.11, crouch), (0.165, lifted_step("L", 0.2)), (0.22, step), (0.33, pl), (0.45, low), (0.55, pl), (0.65, step), (0.70, lifted_step("L", 0.2)), (0.75, crouch), (0.87, reach)], el=14, moving=True)

# push-up, then turn into a side plank (sides alternate)
half = split(dict(side_plank(24, "up"), spin=-50))
half["armR"] = dict(reach_from(half, "R", (0.46, -0.1, -0.02), pole=(0, 1, 0), fingers=(1, 0, 0), back=(0, 0, 1)), lift=0.12)
for k, sp in (("legL", -45), ("legR", 45)):
    x, y, z = half[k]["at"]; half[k] = dict(half[k], spin=sp, at=(x, y, z + 0.12))
side = S(side_plank(29, "up"))
save("burpee_with_side_plank_rotation", 4.6, 46, [(0, st), (0.08, crouch), (0.13, hop), (0.18, pl), (0.25, low), (0.32, pl), (0.39, half), (0.47, side), (0.54, side), (0.61, pl), (0.67, hop), (0.73, crouch), (0.81, off), (0.86, air), (0.93, off)], el=16, two_sides=True, moving=True)

# grasshopper: kick each leg across under the body
def kick():
    p = dict(S(pl)); p["legL"] = ankle_at(-0.46, -0.16, 0.14, pitch=30, pole=(0.3, -0.3, 1)); p["roll"] = 0; return p
def kicks(): return [(0.33, kick()), (0.39, pl), (0.45, mirror(kick()))]
save("grasshopper_burpees", 4.4, 34, down() + kicks() + [(0.51, pl), (0.60, hop), (0.66, crouch), (0.76, off), (0.83, air), (0.92, off)], el=20, moving=True)

# knees to chest, one then the other
def knee(): p = dict(S(pl)); p["legL"] = tucked(z=0.22, y=0.18); p["pel"] = (0, pl["pel"][1], pl["pel"][2] + 0.03); return p
save("knee_to_chest_burpees", 4.4, 62, down() + [(0.33, knee()), (0.39, pl), (0.45, mirror(knee())), (0.51, pl), (0.60, hop), (0.66, crouch), (0.76, off), (0.83, air), (0.92, off)], el=14, moving=True)

# feet hop side to side in the plank
def shift(d): p = dict(S(pl)); p["legL"] = toes(0.07 + d, 0.70); p["legR"] = toes(0.07 - d, 0.70); p["pel"] = (d * 0.2, pl["pel"][1], pl["pel"][2]); return p
def lifted(): p = dict(S(pl)); p["legL"] = toes(0.08, 0.70, 0.14); p["legR"] = toes(0.08, 0.70, 0.14); p["pel"] = (0, pl["pel"][1], pl["pel"][2] + 0.03); return p
save("side_to_side_burpees", 4.6, 34, down() + [(0.32, shift(0.24)), (0.37, lifted()), (0.42, shift(-0.24)), (0.47, lifted()), (0.52, pl), (0.60, hop), (0.66, crouch), (0.76, off), (0.83, air), (0.92, off)], el=24, moving=True)

# different jumps at the top
split_air = dict(air); split_air["legL"] = flat(0.11, Y0 - 0.36, 0.26, pitch=10); split_air["legR"] = foot(0.11, Y0 + 0.42, 0.3, pitch=55, pole=(0.05, -1, -0.2))
split_air["pel"] = (0, Y0, 1.12)
burpee("jump_split_burpees", az=72, a=split_air)
tuck = stand(fk(84, 14, 40), pel=(0, Y0 + 0.02, 1.22), pitch=14, neck=-8, leg=foot(0.12, Y0 - 0.2, 0.62, pitch=10, pole=(0.1, -1, 0.6)))
burpee("jump_tuck_burpees", a=tuck)
wide_off = stand(fk(40, 80, 14), pel=(0, Y0, 0.99), pitch=4, leg=up_toe(0.12, 40))
wide_air = stand(fk(150, 48, 10), pel=(0, Y0, 1.17), leg=flat(0.12, Y0, 0.22, pitch=30))
save("sunrise_burpees", 3.8, 30, down() + [(0.34, low), (0.43, pl), (0.52, hop), (0.59, crouch), (0.69, wide_off), (0.79, wide_air), (0.90, wide_off)], el=14, moving=True)

# one arm: the right hand goes behind the back whenever the left is on the floor
def one(p, x=0.13):
    q = dict(p); q["armL"] = dict(q["armL"], at=(x, -0.67, 0.042)); j = joints(q); w = j["pelvis"] + Vector((-0.02, -0.02, 0.17))
    q["armR"] = wrist(round(-w.x, 3), round(w.y, 3), round(w.z, 3), pole=(1, 0, 0.6), fingers=(-1, 0.2, 0), back=(0, 0, -1)); return q
o_c, o_p, o_l, o_h = one(crouch), one(pl), one(low), one(hop)
save("one_armed_burpees", 3.6, 44, [(0, st), (0.11, o_c), (0.18, o_h), (0.25, o_p), (0.34, o_l), (0.43, o_p), (0.52, o_h), (0.59, o_c), (0.70, off), (0.79, air), (0.89, off)], el=18, two_sides=True, moving=True)

# one leg: the right foot never touches down
def held(p, y, z, pitch=62, x=0.1, out=(0.1, -1, -0.3)): q = dict(p); q["legR"] = foot(x, y, z, pitch=pitch, pole=out); return q
def on_left(p, leg): q = dict(p); q["legL"] = leg; return q
mid_l = flat(0.04, Y0)
s_st = held(on_left(st, mid_l), Y0 + 0.36, 0.34, out=(0.3, -1, 0.0))
s_c = held(on_left(crouch, up_toe(0.06)), Y0 + 0.62, 0.36, 75, 0.16, (0.8, -1, 0.2))
s_h = held(on_left(hop, toes(0.05, 0.24, 0.12, 45)), 0.42, 0.34)
s_p = held(on_left(pl, toes(0.05)), 0.70, 0.28); s_l = held(on_left(low, toes(0.05)), 0.70, 0.30)
s_off = held(on_left(off, toe(0.04, Y0, pitch=40)), Y0 + 0.34, 0.36); s_air = held(on_left(air, flat(0.05, Y0, 0.2, pitch=30)), Y0 + 0.32, 0.5)
save("single_legged_burpees", 3.4, 62, [(0, s_st), (0.11, s_c), (0.18, s_h), (0.25, s_p), (0.34, s_l), (0.43, s_p), (0.52, s_h), (0.59, s_c), (0.70, s_off), (0.79, s_air), (0.89, s_off)], el=14, two_sides=True, moving=True)

# a pistol squat on one leg before going down
front = lambda y, z: foot(0.1, y, z, pitch=-30, pole=(0.1, -0.3, 1))
p_st = stand(fk(30, 12, 30)); p_st["legR"] = front(Y0 - 0.28, 0.14)
p_low = stand(fk(86, 8, 10), pel=(0, Y0 + 0.2, 0.52), pitch=34, neck=-18, leg=flat(0.07)); p_low["legR"] = front(Y0 - 0.55, 0.27)
save("pistol_squat_burpees", 4.8, 62, [(0, st), (0.07, p_st), (0.15, p_low), (0.20, p_low), (0.29, st), (0.36, crouch), (0.41, hop), (0.46, pl), (0.54, low), (0.62, pl), (0.69, hop), (0.75, crouch), (0.83, off), (0.88, air), (0.94, off)], el=14, two_sides=True, moving=True)
