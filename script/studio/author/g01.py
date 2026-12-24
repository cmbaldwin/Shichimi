from lib import *

# calf raises
low = P(arm=fk(4, 9, 14)); high = P(low, pel=(0, 0.01, 1.021), leg=toe())
save("calf_raise", 2.4, 72, [(0, low), (0.38, high), (0.55, high), (0.93, low)])

# narrow squats
top = P(leg=foot(0.075, turn=3), arm=fk(10, 8, 16))
low = P(top, pel=(0, 0.31, 0.53), pitch=40, neck=-28, spine=-3, arm=fk(94, 2, 14), leg=foot(0.075, turn=3, pole=(0.05, -1, 0.1)))
save("narrow_squats", 2.8, 52, [(0, top), (0.42, low), (0.55, low), (0.93, top)])

# sumo squats: wide, toes out, knees over toes, hands together
feet = foot(0.37, turn=38, pole=(0.8, -1, 0.1))
top = chest(P(pel=(0, 0.05, 0.86), pitch=3, leg=feet))
low = chest(P(pel=(0, 0.13, 0.56), pitch=16, neck=-10, leg=feet))
save("sumo_squat", 3.0, 18, [(0, top), (0.42, low), (0.56, low), (0.93, top)])

# pulsing squats: stay low, small bounces
feet = foot(0.17, turn=12, pole=(0.28, -1, 0.1))
a = P(pel=(0, 0.27, 0.64), pitch=34, neck=-24, spine=-3, arm=fk(88, 4, 20), leg=feet)
b = P(a, pel=(0, 0.30, 0.54), pitch=40, neck=-28, arm=fk(94, 4, 14))
save("pulsing_squats", 1.1, 55, [(0, a), (0.5, b)])

# alternating forward lunges
stand = hips(P(pel=(0, 0.043, 0.945), pitch=2, leg=foot(0.11)))
mid = hips(P(pel=(0, -0.09, 0.90), pitch=4, legL=foot(0.11, -0.30, 0.10, pitch=-8), legR=foot(0.11)))
low = hips(P(pel=(0, -0.22, 0.56), pitch=6, neck=-4, legL=foot(0.11, -0.58), legR=toe(0.11, 0.04, pitch=58, pole=(0.05, -1, -0.2))))
save("lunge", 4.6, 66, alternate([(0, stand), (0.09, mid), (0.2, low), (0.27, low), (0.39, mid), (0.46, stand)]))

# rear lunges, one side
stand = hips(P(pel=(0, 0.043, 0.945), pitch=2, leg=foot(0.11)))
mid = hips(P(pel=(0, 0.15, 0.89), pitch=8, legL=foot(0.11, 0.32, 0.12, pitch=30), legR=foot(0.11)))
low = hips(P(pel=(0, 0.27, 0.55), pitch=12, neck=-8, legL=toe(0.11, 0.70, pitch=58, pole=(0.05, -1, -0.2)), legR=foot(0.11)))
save("rear_lunges", 3.0, 40, [(0, stand), (0.2, mid), (0.42, low), (0.55, low), (0.76, mid), (0.93, stand)], two_sides=True)

# lateral lunges, alternating: sit back over one bent leg, the other stays straight
stand = chest(P(pel=(0, 0.043, 0.93), pitch=3, leg=foot(0.12, turn=6)))
step = chest(P(pel=(0.12, 0.10, 0.84), pitch=14, neck=-8, legL=foot(0.36, 0.04, 0.09, turn=8), legR=foot(0.12, turn=6)))
low = chest(P(pel=(0.34, 0.25, 0.62), pitch=34, neck=-22, legL=foot(0.56, turn=14, pole=(0.45, -1, 0.1)), legR=foot(0.12, turn=4, pole=(0.0, -1, 0.1))))
save("lateral_lunge", 4.6, 16, alternate([(0, stand), (0.09, step), (0.2, low), (0.27, low), (0.39, step), (0.46, stand)]))

# curtsy lunges, one side: the left foot steps back and across behind the right
stand = chest(P(pel=(0, 0.043, 0.94), pitch=3, leg=foot(0.12, turn=8)))
mid = chest(P(pel=(-0.04, 0.12, 0.86), pitch=10, legL=foot(-0.06, 0.34, 0.14, pitch=25), legR=foot(0.12, turn=8)))
low = chest(P(pel=(-0.07, 0.20, 0.58), pitch=20, neck=-12, legL=toe(-0.27, 0.52, pitch=55, turn=-20, pole=(-0.1, -1, -0.3)), legR=foot(0.12, turn=8, pole=(0.3, -1, 0.1))))
save("curtsy_lunges", 3.0, 14, [(0, stand), (0.2, mid), (0.42, low), (0.55, low), (0.76, mid), (0.93, stand)], two_sides=True)
