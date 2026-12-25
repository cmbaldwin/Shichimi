from lib import *
stand = P(pel=(0, 0.043, 0.94), pitch=4, neck=-2, legL=foot(0.1), legR=foot(0.1), arm=fk(8, 12, 30))
def run(z=0.96, pitch=6, **kw): return P(pel=(0, 0.043, z), pitch=pitch, neck=-pitch * 0.5, **kw)
ball = lambda: foot(0.09, 0.04 - 0.148, 0.0, kind="toe", pitch=28)

# high knees: running on the spot on the balls of the feet. Each step: land, sink a little, push off into a short flight;
# the free knee comes up to hip height; elbows stay at a right angle and swing opposite to the legs.
def step(z, pitch, legL, legR, armL, armR):
    p = dict(pel=(0, 0.043, z), pitch=pitch, neck=-pitch * 0.5, spine=0, legL=foot(), legR=foot(), armL=armL, armR=armR)
    for side, leg in (("L", legL), ("R", legR)):
        p["leg" + side] = leg if isinstance(leg, dict) else leg_to(p, side, *leg[:3], pitch=leg[3], pole=(0.02, -1, 0.05))
    return p
on = lambda pitch=16: foot(0.09, 0.02 - 0.148, 0.0, kind="toe", pitch=pitch, pole=(0.02, -1, 0.05))
top = step(0.95, 5, (92, 3, 108, 30), on(14), fk(-52, 11, 88), fk(55, 6, 100))       # left knee up, right foot down
sink = step(0.93, 7, (48, 3, 78, 30), on(8), fk(-12, 11, 85), fk(28, 8, 95))
fly = step(1.0, 4, (10, 3, 28, 34), (24, 3, 72, 38), fk(10, 9, 90), fk(8, 9, 90))     # both feet off the floor
save("high_knees", 0.72, 52, alternate([(0, top), (0.14, sink), (0.32, fly)]), moving=True)
def high(fz=0.45): 
    return run(legL=foot(0.1, -0.22, fz, pitch=24), legR=ball(), armR=fk(62, 10, 92), armL=fk(-34, 12, 80))
def change(): return run(0.95, legL=ball(), legR=ball(), armL=fk(12, 12, 88), armR=fk(12, 12, 88))
save("high_knees_and_hold", 2.6, 40, [(0, change()), (0.14, high()), (0.28, change()), (0.42, mirror(high())), (0.56, change()), (0.7, high(0.52)), (0.9, high(0.52))], moving=True, two_sides=True)

# butt kickers: heel comes up behind
def heel():
    p = run(pitch=8, legR=ball(), armR=fk(40, 10, 92), armL=fk(-24, 12, 80), legL=foot(0.1))
    q = raised(p, "L", -8, 132, pole=(0.05, -1, -0.3)); return q
save("butt_kickers", 0.9, 82, alternate([(0, change()), (0.25, heel())]), moving=True)

# standing mountain climbers: climb in place, the opposite hand reaches up
def climb():
    return run(0.95, 8, legL=foot(0.11, -0.22, 0.45, pitch=24), legR=ball(), armR=fk(170, 14, 14), armL=fk(70, 30, 120))
save("standing_mountain_climbers", 1.6, 46, alternate([(0, run(legL=ball(), legR=ball(), armL=fk(110, 26, 80), armR=fk(110, 26, 80))), (0.25, climb())]), moving=True)

# power skips: drive one knee and the opposite arm high, hop off the other foot
def skip():
    return run(1.08, 3, legL=foot(0.1, -0.24, 0.62, pitch=20), legR=foot(0.09, 0.06, 0.12, pitch=40), armR=fk(158, 12, 26), armL=fk(-40, 14, 40))
def load(): return run(0.86, 16, legL=foot(0.1, 0.0), legR=foot(0.1, 0.05), armL=fk(20, 12, 60), armR=fk(20, 12, 60))
save("power_skips", 2.0, 66, alternate([(0, load()), (0.24, skip()), (0.38, skip())]), moving=True)

# kicks: front kicks from the floor, switch kicks with a hop between
guard = dict(armL=fk(34, 14, 118), armR=fk(34, 14, 118))
def chamber(): 
    p = run(0.945, -3, legR=foot(0.09), legL=foot(0.1), **guard); return raised(p, "L", 80, 100)
def snap():
    p = run(0.945, -12, legR=foot(0.09), legL=foot(0.1), **guard); return raised(p, "L", 88, 8)
ready = run(0.93, 6, legL=foot(0.14), legR=foot(0.14), **guard)
save("front_kicks", 2.8, 76, alternate([(0, ready), (0.12, chamber()), (0.21, snap()), (0.3, chamber()), (0.44, ready)]))
hopk = run(1.0, 0, legL=foot(0.09, 0.0, 0.1, pitch=30), legR=foot(0.09, 0.0, 0.1, pitch=30), **guard)
save("switch_kicks", 1.8, 72, alternate([(0, hopk), (0.25, snap())]), moving=True)

# jump rope: small hops on the balls of the feet, hands circle by the hips
def rope(z, fz, a):
    p = run(z, 4, legL=foot(0.07, -0.1, fz, kind="toe", pitch=26), legR=foot(0.07, -0.1, fz, kind="toe", pitch=26), arm=fk(14, 26, 58))
    return place(p, at_shoulder(p, (0.17, -0.12 - 0.04 * math.cos(a), -0.40 + 0.04 * math.sin(a)), pole=(0.3, 1, -0.2), fingers=(0.6, -0.8, 0), back=(0.4, 0, 1)))
save("jump_rope_hops", 0.75, 24, [(i / 4, rope(0.95 + (0.06 if i == 2 else 0.01 if i in (1, 3) else -0.01), 0.07 if i == 2 else 0.0, i / 4 * 2 * math.pi)) for i in range(4)], moving=True)

# jumping oblique twists: hips swing side to side, shoulders stay square
def tw(d, z, fz):
    p = run(z, 8, yaw=d, twist=-d, legL=foot(0.09, 0.04, fz, turn=4), legR=foot(0.09, 0.04, fz, turn=4), arm=fk(62, 30, 88))
    s = spin(dict(p, yaw=0, twist=0), d); s["twist"] = -d
    j = joints(dict(p, yaw=0, twist=0))
    s["arm"] = None
    out = {k: v for k, v in s.items() if v is not None and k not in ("armL", "armR")}
    q = arm_at(dict(p, yaw=0, twist=0)); out["armL"], out["armR"] = q["armL"], q["armR"]; return out
save("jumping_oblique_twists", 1.5, 14, [(0, tw(38, 0.9, 0.0)), (0.25, tw(0, 1.02, 0.12)), (0.5, tw(-38, 0.9, 0.0)), (0.75, tw(0, 1.02, 0.12))], moving=True)

# toe taps: hop and switch, one toe tapping forward
def tap(): return run(0.93, 5, legL=foot(0.1, -0.34, 0.03, pitch=-18), legR=ball(), armL=fk(-10, 14, 50), armR=fk(34, 14, 60))
def air(): return run(1.0, 4, legL=foot(0.1, -0.12, 0.1, pitch=14), legR=foot(0.1, -0.12, 0.1, pitch=14), armL=fk(14, 14, 60), armR=fk(14, 14, 60))
save("toe_tap_hops", 1.4, 68, alternate([(0, air()), (0.25, tap())]), moving=True)

# shadow boxing, one stance: jab with the front hand, cross with the back
base = dict(pel=(0, 0.03, 0.88), pitch=10, neck=-6, legL=foot(0.14, -0.2, turn=-6, pole=(0.1, -1, 0.1)), legR=foot(0.17, 0.26, turn=34, pole=(0.5, -1, 0.1)))
def box(twist, z, jab=0, cross=0):
    p = P(dict(base, pel=(0, 0.03, z)), twist=twist, arm=fk(0, 0, 0))
    j = joints(p); out = {}
    for side, sx, ext in (("L", 1, jab), ("R", -1, cross)):
        sh = j["sh" + side]; head = j["Head"]
        g = Vector((head.x + sx * 0.085, head.y - 0.23, head.z - 0.07)); full = Vector((sh.x * 0.35, sh.y - 0.485, sh.z + 0.02)); w = g.lerp(full, ext)
        out["arm" + side] = wrist(round(w.x * sx, 3), round(w.y, 3), round(w.z, 3), pole=(1, 0.2, -1 + ext), fingers=(-0.2, -1, 0.5 - 0.5 * ext), back=(1 - ext, 0, ext))
    return place(p, out)
g = box(-18, 0.89); jab = box(-34, 0.89, jab=1); cr = box(30, 0.87, cross=1)
sq_feet = dict(legL=foot(0.16, 0.03, turn=10), legR=foot(0.16, 0.03, turn=10))
square = dict(box(0, 0.9), pel=(0, 0.04, 0.9), **sq_feet)
save("shadow_boxing", 2.8, 40, [(0, square), (0.1, g), (0.22, jab), (0.34, g), (0.46, cr), (0.58, g), (0.7, jab), (0.8, g), (0.9, box(-18, 0.87))], two_sides=True)

# ninja tuck jumps: from both knees, swing, snap the feet under into a squat, and step back down
k = kneel(pel=(0, 0.02, 0.535), pitch=8, arm=fk(-34, 10, 24))
tuck = P(pel=(0, 0.02, 0.86), pitch=18, neck=-10, leg=foot(0.14, -0.05, 0.3, pitch=20, pole=(0.2, -1, 0.3)), arm=fk(110, 12, 20))
land = P(pel=(0, 0.2, 0.55), pitch=36, neck=-22, leg=foot(0.16, -0.08, turn=10), arm=fk(74, 6, 30))
one = P(pel=(-0.03, 0.02, 0.53), pitch=10, neck=-6, legL=foot(0.14, -0.20, turn=10), legR=toe(0.12, 0.662, pitch=80, pole=(0.0, -1, -0.6)), arm=fk(30, 10, 60))
save("ninja_tuck_jumps", 3.6, 68, [(0, k), (0.14, tuck), (0.28, land), (0.46, land), (0.64, one), (0.8, k)], moving=True)

# rear lunge into a high knee, one side
back = P(pel=(0, 0.27, 0.56), pitch=18, neck=-12, legL=toe(0.11, 0.70, pitch=58, pole=(0.05, -1, -0.2)), legR=foot(0.11), armL=fk(56, 10, 92), armR=fk(-30, 12, 80))
drive = P(pel=(-0.04, 0.02, 0.96), pitch=2, legL=foot(0.1, -0.24, 0.50, pitch=24), legR=foot(0.09), armL=fk(-30, 12, 80), armR=fk(64, 10, 92))
save("rear_lunge_to_high_knee", 2.6, 45, [(0, back), (0.18, back), (0.45, drive), (0.58, drive), (0.82, P(stand, arm=fk(10, 12, 70)))], two_sides=True)

# single leg jumping deadlift, one side: hinge, then drive up into a hop
def hinge(pitch, z, y, lf):
    p = P(pel=(-0.03, y, z), pitch=pitch, neck=-pitch * 0.35, arm=fk(pitch + 4, 5, 14), legR=foot(0.09, 0.03, pole=(0.1, -1, 0.1)), legL=foot(0.09))
    return raised(p, "L", -lf, 12, abd=2)
hopup = P(pel=(-0.03, 0.02, 1.1), pitch=0, legR=foot(0.09, 0.04, 0.16, pitch=30), legL=foot(0.1, -0.2, 0.55, pitch=20), arm=fk(120, 10, 40))
both = P(pel=(0, 0.043, 0.92), pitch=6, neck=-3, arm=fk(8, 10, 20), legL=foot(0.09), legR=foot(0.09))
save("single_legged_jump_deadlifts", 3.0, 55, [(0, both), (0.14, hinge(40, 0.9, 0.14, 6)), (0.3, hinge(74, 0.83, 0.22, 4)), (0.44, hinge(36, 0.9, 0.13, 2)), (0.6, hopup), (0.76, P(stand, pel=(-0.03, 0.04, 0.9), legL=foot(0.09, 0.1, 0.12, pitch=30), legR=foot(0.09)))], moving=True, two_sides=True)
