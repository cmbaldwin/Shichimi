from lib import *
TOP, LOW = plank(14.5), plank(3.2)
def pushup(slug, top, low, tempo=2.6, az=68, **kw):
    save(slug, tempo, az, [(0, top), (0.45, low), (0.55, low), (0.95, top)], el=14, **kw)
def hands(p, x, y=-0.69, pole=(0.75, 1, 0.25), fingers=(0.1, -1, 0)):
    return P(p, arm=wrist(x, y, 0.042, pole=pole, fingers=fingers))
pushup("diamond_push_ups", hands(TOP, 0.07, -0.56, pole=(1, 0.5, 0.4), fingers=(-0.55, -0.85, 0)), hands(plank(4.5), 0.07, -0.56, pole=(1, 0.5, 0.4), fingers=(-0.55, -0.85, 0)), az=54)
def wide(a):
    p = hands(plank(a), 0.44, -0.66, pole=(1, 0.3, 0.3), fingers=(0.35, -1, 0))
    return P(p, leg=foot(0.34, 0.70, 0.0, kind="toe", pitch=62, pole=(0, 0, -1)))
pushup("star_push_ups", wide(13), wide(3.5), az=50)

# knees down
def knee_pu(a):
    t = math.radians(a); knee = Vector((0, 0.34, 0.095)); d = Vector((0, -math.cos(t), math.sin(t)))
    hip = knee + d * 0.429; pel = hip - rx(90 - a) @ Vector((0, -0.007, 0.022))
    return dict(pel=(0, round(pel.y, 3), round(pel.z, 3)), pitch=90 - a, neck=-18, arm=wrist(0.27, -0.47, 0.042, pole=(0.75, 1, 0.25), fingers=(0.1, -1, 0)),
                leg=ankle_at(0.10, 0.70, 0.34, pitch=95, pole=(0, 0, -1)))
pushup("knee_push_up", knee_pu(29), knee_pu(8))

# one arm, feet wide, the other hand behind the back
def one(a):
    p = P(plank(a, hands=(0.13, -0.66, 0.042)), leg=foot(0.32, 0.70, 0.0, kind="toe", pitch=62, pole=(0, 0, -1)), roll=-8)
    L = dict(p["arm"]); j = joints(p); w = j["pelvis"] + Vector((-0.02, -0.04, 0.17))
    return arms(p, L, wrist(round(-w.x, 3), round(w.y, 3), round(w.z, 3), pole=(1, 0, 0.6), fingers=(-1, 0.2, 0), back=(0, 0, -1)))
two_hands = split_one(split_one(plank(14.5), "arm"), "leg"); two_hands["spin"] = 0
save("one_armed_push_ups", 3.2, 40, [(0, two_hands), (0.16, split_one(one(14), "leg")), (0.46, split_one(one(6), "leg")), (0.58, split_one(one(6), "leg")), (0.86, split_one(one(14), "leg"))], el=16, two_sides=True)

def leg_up(p, side, z=0.45, y=0.71, x=0.12):
    q = split_one(p, "leg"); q["leg" + side] = ankle_at(x, y, z, pitch=80, pole=(0, 0, -1)); return q
save("single_legged_push_ups", 3.2, 55, [(0, split_one(TOP, "leg")), (0.16, leg_up(TOP, "L")), (0.46, leg_up(LOW, "L", 0.40)), (0.58, leg_up(LOW, "L", 0.40)), (0.86, leg_up(TOP, "L"))], el=14, two_sides=True)
save("push_ups_with_leg_lifts", 4.8, 72, alternate([(0, split_one(TOP, "leg")), (0.14, split_one(LOW, "leg")), (0.27, split_one(TOP, "leg")), (0.37, leg_up(TOP, "L", 0.48)), (0.43, leg_up(TOP, "L", 0.48))]), el=14)

# knee to elbow: out to the side (spiderman) or under the body to the other side (cross body)
def knee_to(p, side, x, y, z, pole):
    q = split_one(p, "leg"); q["leg" + side] = ankle_at(x, y, z, pitch=50, pole=pole); return q
spider = knee_to(LOW, "L", 0.45, 0.02, 0.17, (1, -0.3, 0.0))
save("spiderman_push_ups", 4.6, 40, alternate([(0, split_one(TOP, "leg")), (0.2, spider), (0.3, spider), (0.45, split_one(TOP, "leg"))]), el=22)
across = knee_to(TOP, "L", -0.18, 0.08, 0.2, (-0.5, -1, -0.2))
save("cross_body_push_ups", 4.8, 56, alternate([(0, split_one(TOP, "leg")), (0.13, split_one(LOW, "leg")), (0.26, split_one(TOP, "leg")), (0.37, across), (0.43, across)]), el=18)

# clapping: drive up hard enough to clap under the chest
clap_air = P(plank(22), arm=wrist(0.035, -0.50, 0.24, pole=(1, 0.5, 0.2), fingers=(-0.3, -1, 0), back=(1, 0, 0)))
off = plank(19, hands=(0.27, -0.69, 0.13))
save("clapping_push_ups", 2.0, 62, [(0, LOW), (0.18, TOP), (0.3, off), (0.44, clap_air), (0.58, off), (0.72, TOP), (0.86, plank(6))], el=14, moving=True)

# toe touch: from the plank, hips up and one hand reaches back to the other foot
def pike(z=0.80, y=0.12, pitch=128, hx=0.25, hy=-0.47, fy=0.73, pole=(0.7, 0.6, 0.3), **kw):
    p = dict(pel=(0, y, z), pitch=pitch, neck=-6, arm=wrist(hx, hy, 0.042, pole=pole, fingers=(0.1, -1, 0)),
             leg=foot(0.10, fy, 0.0, kind="toe", pitch=50, pole=(0, -1, -0.2)))
    p.update(kw); return p
def touch():                                    # the left foot kicks through under the body to meet the right hand
    p = dict(pel=(0, 0.20, 0.62), pitch=104, neck=-4, twist=-18, arm=wrist(0.25, -0.50, 0.042, pole=(0.7, 0.6, 0.3), fingers=(0.1, -1, 0)),
             leg=foot(0.10, 0.70, 0.0, kind="toe", pitch=62, pole=(0, -1, -0.2)))
    p = split(p); p["legL"] = ankle_at(-0.07, -0.02, 0.30, pitch=-20, pole=(0.3, -1, 0.6))
    j = joints(p); w = j["ankleL"]
    p["armR"] = wrist(round(-(w.x - 0.02), 3), round(w.y - 0.06, 3), round(w.z + 0.06, 3), pole=(0.8, 0.2, 0.5), fingers=(-0.5, -0.6, -0.5), back=(0, 0, 1))
    return p
T = dict(split_one(TOP, "arm"), twist=0); Lw = dict(split_one(LOW, "arm"), twist=0)
save("toe_touch_push_ups", 5.2, 58, alternate([(0, T), (0.13, Lw), (0.26, T), (0.37, touch()), (0.43, touch())]), el=18)

# pike family
a, b = pike(), pike(z=0.72, y=0.02, pitch=140, neck=-20, pole=(0.9, 0.2, 0.5))
pushup("pike_push_up", a, b, az=78)
dd_top = pike(z=0.76, y=0.16, pitch=126, hy=-0.46, fy=0.83)
dd_low = pike(z=0.68, y=0.06, pitch=136, neck=-22, hy=-0.46, fy=0.83, pole=(0.9, 0.2, 0.5))
pushup("downward_dog_push_ups", dd_top, dd_low, tempo=3.0, az=74)
save("alternating_pike_push_ups", 5.4, 72, [(0, pike()), (0.13, b), (0.26, pike()), (0.42, TOP), (0.55, LOW), (0.68, LOW), (0.8, TOP)], el=14)

# divebomber: swoop from the pike down, forward and up, then back the same way; the toes stay put
def dive(z, y, pitch, neck, spine=0, pole=(0.8, 1, 0.3), knee=(0, 0, -1)):
    return dict(pel=(0, y, z), pitch=pitch, neck=neck, spine=spine, arm=wrist(0.27, -0.34, 0.042, pole=pole, fingers=(0.1, -1, 0)),
                leg=foot(0.10, 0.95, 0.0, kind="toe", pitch=70, pole=knee))
start = dive(0.72, 0.32, 128, -6, knee=(0, -0.2, 1)); swoop = dive(0.27, 0.17, 100, -28, -6, knee=(0, 0, 1)); updog = dive(0.22, 0.06, 58, -30, -34, pole=(0.4, 1, 0.1), knee=(0, 0, 1))
save("divebomber_push_ups", 4.6, 76, [(0, start), (0.2, swoop), (0.4, updog), (0.52, updog), (0.72, swoop), (0.92, start)], el=14)

# dolphin: the pike on the forearms, forward to a forearm plank and back
F = forearm_plank()
ew = F["arm"]["at"]
def dolph():
    want = joints(F)["shL"] + Vector((0, 0.13, 0.02))
    p = dict(pel=(0, 0.0, 0.62), pitch=128, neck=-30, arm=wrist(ew[0], ew[1], 0.042, pole=(0.25, 0.2, -1), fingers=(-0.15, -1, 0)),
             leg=foot(0.10, 0.70, 0.0, kind="toe", pitch=56, pole=(0, -1, -0.2)))
    d = want - joints(p)["shL"]; p["pel"] = (0, round(p["pel"][1] + d.y, 3), round(p["pel"][2] + d.z, 3)); return p
def fwd(): return P(F, leg=foot(0.10, 0.70, 0.0, kind="toe", pitch=62, pole=(0, 0, -1)))
save("dolphin_push_ups", 3.4, 74, [(0, dolph()), (0.4, fwd()), (0.55, fwd()), (0.95, dolph())], el=14)

# push-up, then turn into a side plank with the free arm up
def rot(slug, tempo, sp):
    a, b = split(TOP), split(LOW)
    for p in (a, b):
        p["spin"] = 0; p["legL"] = dict(p["legL"], spin=0); p["legR"] = dict(p["legR"], spin=0)
    half = dict(side_plank(24, "up"), spin=-50); half = split(half)
    half["armR"] = dict(reach_from(half, "R", (0.46, -0.1, -0.02), pole=(0, 1, 0), fingers=(1, 0, 0), back=(0, 0, 1)), lift=0.12)
    half["legL"] = dict(half["legL"], spin=-45); half["legR"] = dict(half["legR"], spin=45)
    for k in ("legL", "legR"):
        x, y, z = half[k]["at"]; half[k]["at"] = (x, y, z + 0.12)
    save(slug, tempo, 40, alternate([(0, a), (0.1, b), (0.2, a), (0.27, half), (0.35, sp), (0.42, sp)]), el=16)
rot("push_up_rotation", 6.0, side_plank(29, "up"))
rot("push_ups_with_rotation", 5.6, side_plank(30, "up", neck=-14))
