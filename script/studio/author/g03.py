from lib import *
SL = (0.05, -0.2, 1)
# butterfly hip raises: soles together, knees out
legs = foot(0.04, -0.40, 0.0, turn=-20, pole=(1.0, -0.1, 0.45))
a, b = bridge(2, legs), bridge(26, legs)
save("butterfly_hip_raises", 3.0, 36, [(0, a), (0.4, b), (0.6, b), (0.95, a)], el=24)

# single leg hip raises, one side: the other leg points up
def one(beta):
    p = bridge(beta); p["legR"] = p.pop("leg"); p["legL"] = leg_to(dict(p, legL=foot(0.12, -0.46)), "L", 62 - beta * 0.4, 2, 6); return p
two = bridge(2); two["legL"] = two["legR"] = two.pop("leg")
save("single_legged_hip_raises", 3.2, 36, [(0, two), (0.14, one(2)), (0.42, one(26)), (0.62, one(26)), (0.88, one(2))], el=18, two_sides=True)

# leg spreaders: on the back, straight legs up, open and close
def v_legs(abd):
    p = dict(SUP, neck=8); p.pop("leg"); p["legL"] = leg_to(SUP, "L", 82, abd, 4); p["legR"] = leg_to(SUP, "R", 82, abd, 4); return p
save("leg_spreaders", 2.4, 14, [(0, v_legs(4)), (0.45, v_legs(40)), (0.55, v_legs(40)), (0.95, v_legs(4))], el=24)

# standing leg swings, one side
def swing(flex, knee, abd=3, y=0.04, roll=0, arm=fk(8, 36, 25)):
    p = P(pel=(-0.07, y, 0.93), pitch=4, roll=roll, arm=arm, legR=foot(0.07, 0.04, pole=(0.05, -1, 0.1)))
    p["legL"] = leg_to(dict(p, legL=foot(0.1)), "L", flex, abd, knee); p.pop("leg", None); return p
both_down = P(pel=(0, 0.043, 0.94), pitch=3, roll=0, arm=fk(8, 30, 25), legL=foot(0.1), legR=foot(0.1))
save("leg_swings", 3.6, 55, [(0, both_down), (0.14, swing(-30, 22)), (0.36, swing(64, 8)), (0.58, swing(-30, 22)), (0.8, swing(64, 8))], two_sides=True)
save("side_leg_swings", 3.6, 8, [(0, both_down), (0.14, swing(14, 10, -24, roll=3)), (0.36, swing(6, 6, 48, roll=-8)), (0.58, swing(14, 10, -24, roll=3)), (0.8, swing(6, 6, 48, roll=-8))], two_sides=True)

# standing leg lifts and extensions, alternating
stand = P(pel=(0, 0.043, 0.94), pitch=3, legL=foot(0.1), legR=foot(0.1), arm=fk(10, 24, 24))
def lift(flex, knee):
    p = dict(stand, pel=(-0.05, 0.05, 0.935)); p["legL"] = leg_to(p, "L", flex, 3, knee); p["legR"] = foot(0.08); return p
save("leg_lifts", 3.6, 72, alternate([(0, stand), (0.22, lift(68, 6)), (0.28, lift(68, 6)), (0.46, stand)]))
save("leg_extensions", 4.4, 72, alternate([(0, stand), (0.1, lift(72, 100)), (0.21, lift(78, 8)), (0.29, lift(78, 8)), (0.4, lift(72, 100)), (0.47, stand)]))

# inner thigh twists, alternating: the foot comes up in front, knee out, the other hand meets it
def twist_kick():
    p = P(pel=(-0.06, 0.06, 0.89), pitch=42, neck=-16, spine=18, twist=30, arm=fk(30, 46, 30), legR=foot(0.08), legL=foot(0.1))
    p["legL"] = leg_to(p, "L", 96, 28, 132, pole=(1.0, -0.7, 0.3)); p["legL"]["at"] = (-0.04, -0.25, 0.66)
    j = joints(p); w = j["ankleL"] * 0.35 + j["kneeL"] * 0.65
    p = split_one(p, "arm"); p = arm_at(p)
    p["armR"] = wrist(round(-(w.x + 0.03), 3), round(w.y - 0.02, 3), round(w.z + 0.06, 3), pole=(0.8, 0.3, 0), fingers=(-0.6, -0.4, -0.6), back=(0, -1, 0.3))
    return p
rest = arm_at(P(pel=(0, 0.043, 0.935), pitch=4, twist=0, legL=foot(0.1), legR=foot(0.1), arm=fk(10, 24, 30)))
save("inner_thigh_twists", 2.6, 24, alternate([(0, rest), (0.25, twist_kick()), (0.46, rest)]))

# kneeling squats: from tall on both knees, sit back towards the heels
up = chest(kneel(pel=(0, 0.0, 0.535), pitch=2))
down = chest(kneel(pel=(0, 0.28, 0.37), pitch=34, neck=-22))
save("kneeling_squats", 3.2, 72, [(0, up), (0.42, down), (0.55, down), (0.93, up)])

# squat step ups: from both knees, one foot then the other up into a squat, and back down
k = chest(kneel(pel=(0, 0.02, 0.535), pitch=4))
half = chest(P(pel=(-0.03, 0.02, 0.53), pitch=10, neck=-6, legL=foot(0.14, -0.40, turn=10), legR=toe(0.12, 0.662, pitch=80, pole=(0.0, -1, -0.6))))
sq = chest(P(pel=(0, -0.10, 0.56), pitch=38, neck=-26, legL=foot(0.15, -0.40, turn=10), legR=foot(0.15, -0.40, turn=10)))
kr = mirror(half); kr = chest(P(pel=(0.03, 0.02, 0.53), pitch=10, neck=-6, legR=foot(0.14, -0.40, turn=10), legL=toe(0.12, 0.662, pitch=80, pole=(0.0, -1, -0.6))))
save("squat_step_ups", 5.6, 62, [(0, k), (0.14, half), (0.3, sq), (0.4, sq), (0.56, kr), (0.7, k), (0.85, k)])

# squat cross steps: from a squat one foot steps across in front, and back
feet = foot(0.17, turn=10, pole=(0.28, -1, 0.1))
sq = chest(P(pel=(0, 0.27, 0.62), pitch=34, neck=-23, leg=feet))
lifted = chest(P(pel=(-0.07, 0.18, 0.74), pitch=22, neck=-14, legL=foot(0.04, -0.16, 0.12, turn=14), legR=feet))
crossed = chest(P(pel=(-0.04, 0.13, 0.66), pitch=26, neck=-18, legL=foot(-0.20, -0.22, 0.0, turn=16, pole=(-0.1, -1, 0.1)), legR=feet))
save("squat_cross_steps", 4.4, 20, alternate([(0, sq), (0.1, lifted), (0.2, crossed), (0.28, crossed), (0.38, lifted), (0.46, sq)]))

# bulgarian split squat, one side: rear foot on the chair behind
def bsq(z, y, pitch):
    return hips(P(pel=(0, y, z), pitch=pitch, neck=-pitch * 0.5, legR=foot(0.11, -0.22, pole=(0.05, -1, 0.1)),
                  legL=foot(0.11, 0.65, 0.47, kind="toe", pitch=86, pole=(0.05, -0.7, -0.8))))
tall = hips(P(pel=(0, 0.043, 0.945), pitch=2, neck=0, legL=foot(0.11), legR=foot(0.11)))
step = hips(P(pel=(0, -0.02, 0.90), pitch=6, neck=-3, legL=foot(0.12, 0.34, 0.45, pitch=60, pole=(0.05, -0.7, -0.4)), legR=foot(0.11, -0.22)))
save("bulgarian_split_squat", 4.4, 46, [(0, tall), (0.12, step), (0.24, bsq(0.84, 0.03, 8)), (0.44, bsq(0.56, 0.08, 16)), (0.56, bsq(0.56, 0.08, 16)), (0.76, bsq(0.84, 0.03, 8)), (0.88, step)], chair=[0.60, 1.02], two_sides=True)
