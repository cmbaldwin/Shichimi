from lib import *
P2 = P
# squats to overhead reach
feet = foot(0.17, turn=12, pole=(0.28, -1, 0.1))
top = P(leg=feet, arm=fk(8, 8, 16)); low = P(top, pel=(0, 0.30, 0.54), pitch=40, neck=-28, spine=-3, arm=fk(84, 4, 30))
up = P(top, pel=(0, 0.03, 0.952), pitch=-2, neck=-4, arm=fk(172, 17, 10))
save("squats_to_overheads", 3.4, 55, [(0, low), (0.3, top), (0.45, up), (0.58, up), (0.74, top), (0.92, low)])

# squat with side leg lift, alternating
feet = foot(0.14, turn=10, pole=(0.22, -1, 0.1))
top = chest(P(pel=(0, 0.043, 0.94), pitch=3, leg=feet)); low = chest(P(pel=(0, 0.29, 0.56), pitch=36, neck=-24, leg=feet))
s = chest(P(pel=(-0.13, 0.04, 0.93), pitch=2, roll=-7, leg=feet))
s["legL"] = leg_to(s, "L", 2, 42, 4, pitch=0, turn=8); s["legR"] = feet; s.pop("leg")
save("squat_with_side_lifts", 4.8, 14, alternate([(0, top), (0.12, low), (0.17, low), (0.29, top), (0.38, s), (0.43, s)]))

# plie squats and variants: wide, toes well out, torso tall
feet = foot(0.36, turn=45, pole=(1.0, -0.9, 0.1))
top = P(pel=(0, 0.05, 0.86), pitch=2, leg=feet, arm=fk(30, 14, 30)); low = P(top, pel=(0, 0.09, 0.57), pitch=7, neck=-4, arm=fk(62, 10, 28))
save("plie_squats", 3.0, 14, [(0, top), (0.42, low), (0.56, low), (0.93, top)])
otop = P(top, arm=fk(172, 16, 12)); olow = P(low, arm=fk(168, 18, 16))
save("plie_overhead_squats", 3.0, 14, [(0, otop), (0.42, olow), (0.56, olow), (0.93, otop)])
heels = foot(0.36, -0.05, kind="toe", pitch=28, turn=45, pole=(1.0, -0.9, 0.1))
ctop = chest(P(pel=(0, 0.02, 0.915), pitch=2, leg=heels)); clow = chest(P(pel=(0, 0.07, 0.63), pitch=8, neck=-4, leg=heels))
save("plie_calf_squats", 3.0, 24, [(0, ctop), (0.42, clow), (0.56, clow), (0.93, ctop)])

# pop squats: hop out into a squat and back
def pop(x, z, y, pitch, lift=0.0, w=0.0): return chest(P(pel=(0, y, z), pitch=pitch, neck=-pitch * 0.6, leg=foot(x, 0.03, w, turn=6 + x * 60, pole=(x * 1.6, -1, 0.1), lift=lift)))
closed, air, wide = pop(0.09, 0.93, 0.043, 3), pop(0.22, 0.98, 0.07, 8, w=0.08), pop(0.36, 0.62, 0.20, 26)
save("pop_squats", 1.6, 18, [(0, closed), (0.22, air), (0.45, wide), (0.55, wide), (0.78, air)], moving=True)

# knee tap reverse lunges, alternating: the back knee brushes the floor
stand = hips(P(pel=(0, 0.043, 0.945), pitch=2, leg=foot(0.11)))
mid = hips(P(pel=(0, 0.15, 0.89), pitch=8, legL=foot(0.11, 0.32, 0.12, pitch=30), legR=foot(0.11)))
low = hips(P(pel=(0, 0.25, 0.505), pitch=14, neck=-9, legL=toe(0.11, 0.66, pitch=62, pole=(0.05, -0.8, -0.6)), legR=foot(0.11)))
save("knee_tap_reverse_lunges", 4.8, 70, alternate([(0, stand), (0.09, mid), (0.2, low), (0.27, low), (0.39, mid), (0.46, stand)]))

# rear lunge to front kick, one side
ready = chest(P(pel=(0, 0.043, 0.94), pitch=3, leg=foot(0.11)))
back = chest(P(pel=(0, 0.27, 0.56), pitch=18, neck=-12, legL=toe(0.11, 0.70, pitch=58, pole=(0.05, -1, -0.2)), legR=foot(0.11)))
knee = chest(P(pel=(0, 0.09, 0.93), pitch=-2, legR=foot(0.11), arm=None)); knee["legL"] = leg_to(knee, "L", 80, 2, 95)
kick = chest(P(pel=(0, 0.11, 0.93), pitch=-8, neck=6, legR=foot(0.11), arm=None)); kick["legL"] = leg_to(kick, "L", 86, 2, 6)
for p in (knee, kick): p.pop("leg", None)
save("rear_lunge_to_kick", 3.4, 45, [(0, ready), (0.2, back), (0.32, back), (0.48, ready), (0.57, knee), (0.66, kick), (0.77, knee), (0.9, ready)], two_sides=True)

# rear lunges with a twist over the front leg
def clasp(p): return place(p, near(p, "spine_03", (0.04, -0.33, -0.04), pole=(1, 0.2, -0.6), fingers=(-0.35, -0.93, 0), back=(1, 0, 0)))
stand = clasp(P(pel=(0, 0.043, 0.945), pitch=3, twist=0, leg=foot(0.11)))
low = clasp(P(pel=(0, 0.27, 0.56), pitch=14, neck=-9, twist=0, legL=toe(0.11, 0.70, pitch=58, pole=(0.05, -1, -0.2)), legR=foot(0.11)))
turn = clasp(P(low, twist=-55, legL=toe(0.11, 0.70, pitch=58, pole=(0.05, -1, -0.2)), legR=foot(0.11)))
save("rear_lunges_with_rotation", 3.4, 35, [(0, stand), (0.25, low), (0.45, turn), (0.56, turn), (0.72, low), (0.93, stand)], two_sides=True)

# single leg deadlift, one side: hinge, the free leg trails, hands reach for the floor
stand = P(pel=(0, 0.043, 0.94), pitch=3, legL=foot(0.09), legR=foot(0.09), arm=fk(6, 8, 14))
def hinge(pitch, z, y, lf):
    p = P(pel=(-0.03, y, z), pitch=pitch, neck=-pitch * 0.35, arm=fk(pitch + 4, 5, 14), legR=foot(0.09, 0.03, pole=(0.1, -1, 0.1)))
    p["legL"] = leg_to(dict(p, legL=foot(0.09)), "L", -lf, 2, 12); p.pop("leg", None); return p
save("single_legged_deadlifts", 3.2, 55, [(0, stand), (0.2, hinge(38, 0.91, 0.14, 4)), (0.44, hinge(78, 0.84, 0.24, 2)), (0.56, hinge(78, 0.84, 0.24, 2)), (0.78, hinge(38, 0.91, 0.14, 4))], two_sides=True)

# pistol squats, one side
stand = P(pel=(0, 0.043, 0.94), pitch=3, legL=foot(0.09), legR=foot(0.09), arm=fk(20, 8, 16))
def pistol(z, y, pitch, lf, knee):
    p = P(pel=(-0.04, y, z), pitch=pitch, neck=-pitch * 0.6, spine=4, arm=fk(90 + pitch * 0.4, 2, 12), legR=foot(0.07, 0.03, turn=6, pole=(0.1, -1, 0.1)))
    p["legL"] = leg_to(dict(p, legL=foot(0.09)), "L", lf, 4, knee, lift=0.07); p.pop("leg", None); return p
save("pistol_squats", 3.4, 42, [(0, stand), (0.2, pistol(0.81, 0.12, 16, 62, 8)), (0.45, pistol(0.46, 0.26, 42, 138, 4)), (0.56, pistol(0.46, 0.26, 42, 138, 4)), (0.8, pistol(0.81, 0.12, 16, 62, 8))], two_sides=True)
