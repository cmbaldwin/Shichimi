from lib import *
# standing arms and trunk
base = P(pel=(0, 0.043, 0.935), pitch=3, leg=foot(0.14, turn=8), arm=fk(6, 10, 20))

# arm circles: straight arms out to the sides, small circles
def circle(i):
    a = i / 8 * 2 * math.pi
    return at_shoulder(base, (0.47, 0.10 * math.cos(a), 0.11 * math.sin(a) + 0.02), pole=(0, 1, -0.3), fingers=(1, 0, 0), back=(0, 0, 1))
save("arm_circles", 1.2, 14, [(i / 8, circle(i)) for i in range(8)])

# curls: elbows stay by the sides
low = P(base, arm=fk(4, 9, 16)); high = P(base, arm=fk(10, 9, 134))
save("biceps_curls", 2.4, 58, [(0, low), (0.4, high), (0.52, high), (0.93, low)])
rl, rh = palms(low, back=(0.3, -0.9, 0.2)), palms(P(base, arm=fk(10, 9, 118)), back=(0, -0.4, 0.9))
save("reverse_curls", 2.4, 58, [(0, rl), (0.4, rh), (0.52, rh), (0.93, rl)])

# chest expanders: from straight ahead, open wide to the sides
closed = P(base, arm=fk(90, 2, 10)); wide = P(base, spine=-4, arm=fk(90, 100, 12))
save("chest_expanders", 2.4, 18, [(0, closed), (0.42, wide), (0.54, wide), (0.95, closed)], el=20)

# chest squeeze: palms pressed together, push out and draw back
def press(y, z): return place(base, near(base, "spine_03", (0.022, y, z), pole=(1, 0.1, -0.35), fingers=(-0.18, -0.6, 0.78), back=(1, 0, 0)))
save("chest_squeeze", 2.6, 42, [(0, press(-0.24, -0.06)), (0.42, press(-0.46, 0.02)), (0.56, press(-0.46, 0.02)), (0.95, press(-0.24, -0.06))])

# overhead presses
bottom = at_shoulder(base, (0.13, -0.09, 0.05), pole=(0.6, 0.1, -1), fingers=(0, -0.1, 1), back=(0.1, 1, 0))
top = at_shoulder(base, (0.03, -0.01, 0.485), pole=(1, 0.1, 0), fingers=(-0.1, 0, 1), back=(0.1, 1, 0))
mid = at_shoulder(base, (0.17, -0.07, 0.27), pole=(0.9, 0.1, -0.5), fingers=(-0.05, -0.1, 1), back=(0.1, 1, 0))
save("overhead_presses", 2.6, 24, [(0, bottom), (0.22, mid), (0.42, top), (0.54, top), (0.74, mid), (0.95, bottom)])

# triceps extensions: upper arms stay up, the hands drop behind the head
up = at_shoulder(base, (-0.11, 0.0, 0.478), pole=(0.2, -1, 0), fingers=(0, 0, 1), back=(0, 1, 0))
down = at_shoulder(base, (-0.11, 0.19, 0.13), pole=(0.25, -0.75, 0.66), fingers=(0, 0.5, -0.85), back=(0, 0.5, 0.85))
half = at_shoulder(base, (-0.11, 0.21, 0.36), pole=(0.2, -1, 0.3), fingers=(0, 0.6, 0.6), back=(0, 0.7, -0.7))
save("triceps_extensions", 2.8, 72, [(0, up), (0.24, half), (0.42, down), (0.52, down), (0.74, half), (0.95, up)])

# triceps lifts: lean forward, straight arms rise behind the back
lean = P(pel=(0, 0.14, 0.89), pitch=36, neck=-24, leg=foot(0.13, turn=8), arm=fk(-6, 9, 14))
a, b = lean, P(lean, arm=fk(-36, 9, 14))
save("triceps_lifts", 1.9, 74, [(0, a), (0.42, b), (0.56, b), (0.95, a)])

# standing knee crunches, alternating: reach up, then pull the elbows down to the raised knee
reach = P(pel=(0, 0.043, 0.94), pitch=0, legL=foot(0.11), legR=foot(0.11), arm=fk(165, 22, 20))
def knee_up():
    p = P(pel=(-0.05, 0.05, 0.92), pitch=12, spine=16, neck=-6, legR=foot(0.08), arm=fk(62, 26, 124), legL=foot(0.11))
    p["legL"] = leg_to(p, "L", 100, 6, 112); return p
save("standing_knee_crunch", 2.8, 62, alternate([(0, reach), (0.22, knee_up()), (0.3, knee_up()), (0.46, reach)]))

# shoulder blade squeezes, seated cross-legged
legs = dict(legL=foot(-0.13, -0.36, 0.02, turn=-55, pole=(1.0, -0.15, 0.1)), legR=foot(-0.13, -0.24, 0.02, turn=-55, pole=(1.0, -0.15, 0.1)))
sit = P(dict(pel=(0, 0.02, 0.135), pitch=0, neck=0, **legs), arm=fk(12, 24, 92))
fwd = P(sit, spine=5, arm=fk(34, 20, 82)); back = P(sit, spine=-7, neck=2, arm=fk(-30, 24, 112))
save("seated_shoulder_blade_squeezes", 3.0, 58, [(0, fwd), (0.42, back), (0.6, back), (0.95, fwd)], el=16)

# shoulder pull: one arm held straight across the chest by the other forearm
def pull(y, z, lean):
    p = P(base, spine=lean)
    j = joints(p); c = j["spine_03"]
    p = split_one(p, "arm")
    p["armL"] = wrist(round(c.x - 0.26, 3), round(c.y - y, 3), round(c.z + z, 3), pole=(0.1, -1, -0.2), fingers=(-1, 0, 0), back=(0, -1, 0))
    p["armR"] = wrist(0.0, round(c.y - y - 0.07, 3), round(c.z + z - 0.02, 3), pole=(1, 0, -0.8), fingers=(-0.3, 0.1, 0.95), back=(0, -1, 0))
    return p
rest = arm_at(P(base, spine=0, arm=fk(30, 14, 40)))
save("shoulder_pull", 4.0, 20, [(0, rest), (0.2, pull(0.22, 0.09, 0)), (0.52, pull(0.19, 0.10, -2)), (0.8, pull(0.22, 0.09, 0))], two_sides=True)

# arm haulers: face down, straight arms sweep from ahead of the head to the hips, chest just off the floor
def prone(flex, abd, elbow=12, lift=0):
    p = dict(pel=(0, 0.1, 0.14), pitch=88, spine=-10 - lift, neck=-14, arm=fk(0, 0, 0), leg=foot(0.11, 1.0, 0.0))
    p["leg"] = None; q = {k: v for k, v in p.items() if v is not None}
    q["legL"] = leg_to(q, "L", -2, 4, 4, pitch=80); q["legR"] = q["legL"]
    q["arm"] = fk(flex, abd, elbow); return arm_at(q)
def haul(dx, dy, z, pole=(1, 0, 0.6), f=(0, -1, 0)):
    q = prone(0, 0, 0); q.pop("armL"); q.pop("armR")
    return at_shoulder(q, (0, 0, 0)) if False else dict(q, arm=wrist(dx, dy, z, pole=pole, fingers=f, back=(0, 0, 1)))
j = joints(prone(0, 0, 0)); sh = j["shL"]
def h(dx, dy, z, **kw):
    q = haul(round(sh.x + dx, 3), round(sh.y + dy, 3), z, **kw); return q
ahead = h(0.0, -0.485, 0.14); side = h(0.485, 0.0, 0.17, pole=(0, 1, 0.5), f=(1, 0, 0)); hip = h(0.03, 0.47, 0.19, f=(0, 1, 0))
out = h(0.34, -0.34, 0.16, f=(0.7, -0.7, 0)); in_ = h(0.34, 0.34, 0.18, pole=(1, 0, 0.6), f=(0.7, 0.7, 0))
save("arm_haulers", 3.4, 40, [(0, ahead), (0.12, out), (0.24, side), (0.36, in_), (0.47, hip), (0.62, in_), (0.73, side), (0.85, out)], el=28)
