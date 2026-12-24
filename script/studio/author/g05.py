from lib import *
# jumps: crouch, take off, fly, land
def feet(x=0.13, z=0.0, y=0.04, turn=10, **kw): return foot(x, y, z, turn=turn, pole=kw.pop("pole", (x * 1.6, -1, 0.1)), **kw)
def stance(z, y, pitch, leg, arm, **kw): return P(dict(pel=(0, y, z), pitch=pitch, neck=-pitch * 0.55, leg=leg, arm=arm), **kw)
stand = stance(0.93, 0.043, 4, feet(), fk(8, 12, 30))
crouch = stance(0.66, 0.22, 32, feet(), fk(-36, 12, 28))
deep = stance(0.52, 0.29, 40, feet(0.17), fk(-30, 12, 24))
off = stance(0.99, 0.01, 4, foot(0.12, -0.02, 0.01, kind="toe", pitch=40), fk(120, 14, 26))
air = stance(1.19, 0.03, 2, feet(0.13, 0.24, pitch=28), fk(164, 16, 14))
def jump(slug, az=50, tempo=1.7, low=crouch, top=air, extra=None):
    save(slug, tempo, az, [(0, low), (0.2, off), (0.42, top), (0.66, off), (0.8, low)], moving=True)
jump("squat_jumps", low=deep)
tuck = stance(1.22, 0.06, 14, foot(0.12, -0.16, 0.62, pitch=10, pole=(0.1, -1, 0.6)), fk(84, 14, 40))
jump("jump_tucks", top=tuck)
star = stance(1.2, 0.03, 0, foot(0.62, 0.04, 0.3, pitch=15, turn=15, pole=(0.3, -1, 0.1)), fk(8, 136, 8))
jump("star_jumps", az=14, top=star)
pike = stance(1.2, 0.2, 24, foot(0.13, -0.66, 0.78, pitch=-55, pole=(0.05, -0.2, 1)), fk(98, 6, 6))
jump("pike_jumps", az=70, tempo=1.9, top=pike)
squat_touch = arm_at(stance(0.43, 0.30, 62, feet(0.24, turn=22), fk(56, 0, 6)))
for k, sx in (("armL", 1), ("armR", -1)): squat_touch[k] = wrist(0.1, -0.14, 0.17, pole=(1, 0.4, 0.2), fingers=(0, -0.3, -1), back=(0, -1, 0.2))
save("frog_jumps", 1.9, 40, [(0, squat_touch), (0.2, arm_at(off)), (0.42, arm_at(air)), (0.66, arm_at(off)), (0.82, squat_touch)], moving=True)
wfeet = feet(0.36, turn=45); wcrouch = stance(0.60, 0.11, 12, wfeet, fk(34, 10, 30))
woff = stance(0.98, 0.04, 3, foot(0.22, 0.0, 0.02, kind="toe", pitch=35, turn=35), fk(100, 22, 24))
wair = stance(1.14, 0.04, 2, foot(0.2, 0.04, 0.2, pitch=30, turn=35), fk(160, 30, 16))
save("plie_squat_jumps", 1.8, 16, [(0, wcrouch), (0.2, woff), (0.42, wair), (0.66, woff), (0.82, wcrouch)], moving=True)
low2 = stance(0.56, 0.27, 38, feet(0.17), fk(84, 4, 24)); up2 = stance(0.66, 0.23, 33, feet(0.17), fk(80, 4, 30))
save("pulse_and_jump_squats", 3.0, 52, [(0, low2), (0.12, up2), (0.24, low2), (0.36, up2), (0.47, low2), (0.56, off), (0.67, air), (0.8, off), (0.9, crouch)], moving=True)

# half turns and full turns, there and back
def turning(total, n):
    keys = [(0, crouch)]
    for i, f in enumerate(n): keys.append(f)
    return keys
def spin_jump(slug, deg, tempo):
    half = [(0, spin(deep, 0)), (0.07, spin(off, deg * 0.08)), (0.13, spin(air, deg * 0.3)), (0.19, spin(air, deg * 0.7)), (0.26, spin(off, deg * 0.95)), (0.34, spin(deep, deg))]
    back = [(0.5, spin(deep, deg)), (0.57, spin(off, deg * 0.92)), (0.63, spin(air, deg * 0.7)), (0.69, spin(air, deg * 0.3)), (0.76, spin(off, deg * 0.05)), (0.84, spin(deep, 0))]
    save(slug, tempo, 36, half + back, moving=True)
spin_jump("180_degree_jump_squats", 180, 3.6)
spin_jump("360_degree_jump_squats", 360, 4.4)

# lunge jumps
def lunge(z=0.58, pitch=8, arm=None):
    return P(pel=(0, -0.02, z), pitch=pitch, neck=-4, legL=foot(0.11, -0.36), legR=toe(0.11, 0.55, pitch=58, pole=(0.05, -1, -0.2)), arm=arm or fk(30, 14, 88))
switch = P(pel=(0, -0.02, 1.08), pitch=4, legL=foot(0.11, -0.04, 0.26, pitch=25), legR=foot(0.11, 0.1, 0.26, pitch=30), arm=fk(96, 14, 60))
save("split_jumps", 2.2, 72, alternate([(0, lunge()), (0.14, lunge(0.55)), (0.32, switch)]), moving=True)
def sq(z=0.56): return stance(z, 0.27, 36, feet(0.17), fk(84, 4, 30))
save("lunges_to_squat_jumps", 5.6, 62, alternate([(0, lunge()), (0.09, lunge(0.55)), (0.19, sq()), (0.26, off), (0.33, air), (0.4, off), (0.44, sq())]), moving=True)

# curtsy lunge with a jump, one side
curtsy = P(pel=(-0.07, 0.2, 0.58), pitch=20, neck=-12, legL=toe(-0.27, 0.52, pitch=55, turn=-20, pole=(-0.1, -1, -0.3)), legR=foot(0.12, turn=8, pole=(0.3, -1, 0.1)), arm=fk(44, 6, 74))
up = P(pel=(0, 0.05, 1.12), pitch=3, legL=foot(0.1, 0.05, 0.22, pitch=28), legR=foot(0.1, 0.05, 0.22, pitch=28), arm=fk(130, 16, 20))
def withfeet(p, a): return P(p, arm=a)
save("curtsy_lunges_with_jump", 2.4, 18, [(0, curtsy), (0.15, curtsy), (0.34, P(stand, arm=fk(60, 14, 50))), (0.5, up), (0.68, P(crouch, arm=fk(30, 12, 50)))], moving=True, two_sides=True)

# feet crossing and side hops
def hop(x, z, fz, legL=None, legR=None, arm=fk(10, 34, 40)):
    return P(pel=(x, 0.043, z), pitch=6, neck=-3, legL=legL or foot(0.1, 0.04, fz, turn=8), legR=legR or foot(0.1, 0.04, fz, turn=8), arm=arm)
wide = P(pel=(0, 0.043, 0.89), pitch=6, neck=-3, leg=foot(0.33, 0.04, turn=10, pole=(0.3, -1, 0.1)), arm=fk(4, 82, 12))
def cross(front):
    a, b = foot(-0.07, -0.08, turn=8, pole=(0.0, -1, 0.1)), foot(-0.07, 0.17, turn=8, pole=(0.0, -1, 0.1))
    return P(pel=(0, 0.043, 0.91), pitch=6, neck=-3, legL=a if front == "L" else b, legR=b if front == "L" else a, arm=fk(52, -14, 30))
air_c = hop(0, 1.01, 0.1, arm=fk(14, 46, 24))
save("criss_cross_jumps", 2.0, 14, [(0, wide), (0.12, air_c), (0.25, cross("L")), (0.37, air_c), (0.5, wide), (0.62, air_c), (0.75, cross("R")), (0.87, air_c)], moving=True)
def side(x): return P(pel=(x, 0.08, 0.84), pitch=14, neck=-8, leg=foot(0.09, 0.04, turn=4), arm=fk(34, 16, 74), legL=foot(0.09 + x, 0.04), legR=foot(0.09 - x, 0.04))
def side_air(): return P(pel=(0, 0.05, 1.04), pitch=6, neck=-3, legL=foot(0.09, 0.04, 0.16, pitch=20), legR=foot(0.09, 0.04, 0.16, pitch=20), arm=fk(50, 18, 66))
save("side_to_side_jumps", 1.3, 14, [(0, side(0.24)), (0.25, side_air()), (0.5, side(-0.24)), (0.75, side_air())], moving=True)

# skating: land on one leg, the other sweeps behind
def skate(z=0.72):
    p = P(pel=(0.3, 0.16, z), pitch=34, neck=-20, roll=4, twist=10, legL=foot(0.34, 0.0, 0.0, turn=8, pole=(0.3, -1, 0.1)),
          legR=foot(0.02, 0.50, 0.14, pitch=45, turn=-10, pole=(-0.1, -1, 0.0)), arm=fk(0, 0, 0))
    p = split_one(p, "arm"); p["armL"] = fk(-34, 26, 26); p["armR"] = fk(66, -22, 62); return p
def glide(z, fz): return P(pel=(0, 0.14, z), pitch=26, neck=-14, roll=0, twist=0, legL=foot(0.2, 0.1, fz, pitch=20), legR=foot(0.2, 0.1, fz, pitch=20), armL=fk(14, 22, 44), armR=fk(14, 22, 44))
save("skater_hops", 1.8, 14, [(0, skate()), (0.25, glide(0.94, 0.14)), (0.5, mirror(skate())), (0.75, glide(0.94, 0.14))], moving=True)
save("lateral_skaters", 2.2, 30, [(0, skate()), (0.12, skate(0.69)), (0.3, glide(0.9, 0.1)), (0.5, mirror(skate())), (0.62, mirror(skate(0.69))), (0.8, glide(0.9, 0.1))], moving=True)
def slide(): return P(pel=(0, 0.16, 0.74), pitch=30, neck=-18, roll=0, twist=0, legL=foot(0.3, 0.06, pole=(0.25, -1, 0.1)), legR=foot(0.3, 0.06, pole=(0.25, -1, 0.1)), armL=fk(30, 14, 40), armR=fk(30, 14, 40))
save("skater_slides", 2.8, 30, [(0, skate(0.66)), (0.25, slide()), (0.5, mirror(skate(0.66))), (0.75, slide())], moving=True)
