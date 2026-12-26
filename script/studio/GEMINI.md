# Making the rest of the exercise clips with Gemini

209 moves in the catalog (268 workouts use them). 6 have new clips, 203 are left: see `TODO.md`.

## The plan

The slow part is writing each move's key poses and checking them, not rendering. So a move is now one small file,
`moves/<slug>.json`, that an agent can write, check and fix by itself on your Mac.

1. **Antigravity** (Gemini's coding agent, runs on your Mac in this repo) writes moves in batches of up to 8, runs the
   checks, looks at a sheet of frames, fixes, and renders. Prompts 1 and 2.
2. **Gemini app**: a second opinion on any sheet you are not sure of. Prompt 3.
3. You watch the clips, tick them in `TODO.md`, publish and deploy.

NotebookLM has no part in this. Gemini's video generator (Omni) can restyle one of these clips; try it on one clip
before counting on it (prompt 4).

Try one batch first and watch the results before starting the rest.

## What would raise the quality further

This plan gets all the clips made. It will not make them look like a film render: the figure is a free base model
and the motion is written by hand. The two things that would raise it are a better character, built once and reused
by every clip, and motion taken from your own filming (`script/seven/FILMING.md`).

## Commands

```sh
script/studio/make.sh check  squat      # numbers only
script/studio/make.sh sheet  squat      # tmp/studio/sheets/squat.png (6 frames, left to right, top to bottom)
script/studio/make.sh render squat      # tmp/studio/out/squat.{mp4,webp}
script/studio/make.sh publish squat     # copies them into public/videos/
```
Needs Blender (4.4 at /Applications, or `BLENDER=/path`) and ffmpeg. `all` works in place of names.

## A move file

The figure stands at the origin, facing -y. z is up. **+x is the figure's left.** Units are metres and degrees.
Targets are written for the left side; on the right side x is mirrored for you, so both sides use positive x to mean
"outward".

```json
{ "tempo": 3.0,           // seconds per loop
  "az": 52, "el": 12,     // camera: 0 is straight in front, 90 is side on; el is height angle
  "moving": false,        // true for jumps: skips the planted-contact check
  "chair": [-0.218, -0.64],   // only for chair moves: seat from near y to far y, seat height 0.45
  "keys": [ { "t": 0, "pel": [0, 0.043, 0.945], "arm": {...}, "leg": {...} }, ... ] }
```
(Real files are plain JSON with no comments.)

Each key is a pose at phase `t` (0 up to, not including, 1). The last key blends back into the first. Motion flows
through in-between keys and settles where it turns or where two keys match (a hold). Arms and head trail the hips a
little automatically. **Every key needs the same fields as the first one.**

| field | meaning |
|---|---|
| `pel` | pelvis position. Standing: `[0, 0.043, 0.945]` |
| `pitch` | torso tip, + forward. -90 lies on the back (head toward +y), +90 lies face down |
| `spine`, `neck` | extra bend, + curls forward. When leaning forward give `neck` a negative value to keep the eyes ahead |
| `yaw`, `twist`, `roll`, `spin` | turn the whole torso, twist the ribcage, tip sideways, rotate about the body's own long axis (-90 for a side plank on the left arm) |
| `arm` or `armL`+`armR` | `{"fk": [flex, abduct, elbow]}` for a free arm (a fourth number lowers the least elbow bend, 14 by default), or `{"at": [x,y,z], "pole": [...], "fingers": [...], "back": [...]}` to place the wrist |
| `leg` or `legL`+`legR` | `{"at": [x,y,z]}` to place the foot, or `{"fk": [flex, abduct, knee]}` for a free leg |

Free arm: `flex` swings forward (0 down, 90 ahead, 180 up), `abduct` out to the side (90 is a T, 168 overhead).

Placed wrist: on the floor use z = 0.042. `pole` is where the elbow points, `fingers` where the fingers point,
`back` where the back of the hand faces (default up).

Placed foot: `at` is the point of the shoe touching the surface (floor z = 0, chair seat 0.45).
`"kind": "toe"` puts that point at the ball of the foot (also give `"pitch"` 35 to 62 to raise the heel); note the
ball is 0.148 m ahead (-y) of the flat-foot point, so shift `y` when a foot goes from flat to toe. `turn` turns
toes out, `pole` is where the knee points, `lift` adds an arc of that height on the way into the key.

Body: shoulders at x 0.21, z 1.46; upper arm 0.25, forearm 0.24, thigh 0.43, shin 0.46; hip to shoulder about 0.5.

Worked examples in `moves/`: `squat` (standing), `jumping_jacks` (jumps), `push_up` (face down, hands placed),
`glute_bridge` (on the back), `step_up` (chair, one foot at a time).

## What the check numbers mean

| number | good |
|---|---|
| `floor_cm` | how far anything sinks into the floor: under 1 |
| `prop_cm` | how far anything goes into the chair: under 1 |
| `gap_cm` | planted hands and feet, distance off the surface: between -1 and 1 |
| `miss_cm` | only shown when a placed wrist or foot is out of reach: move the target closer |
| `elbow`, `knee` | smallest and largest bend: 0 is straight, never above 150 |

A move that passes the numbers can still be wrong. Look at the sheet: right exercise, joints bending the natural
way, nothing floating or passing through anything, both sides where the exercise alternates, a clean loop.

## Prompts

### 1. First run (Antigravity, opened on this repo)

```
Read script/studio/GEMINI.md and the files in script/studio/moves/. Run `script/studio/make.sh check squat` and
`script/studio/make.sh sheet squat`. Open tmp/studio/sheets/squat.png and describe the six frames. If you cannot
open images, say so and stop.
```

### 2. One batch (Antigravity; paste lines from TODO.md)

```
Make new exercise clips for these moves from script/studio/TODO.md:
<paste up to 8 lines>

For each one:
1. Say in two lines how the exercise is done: start, end, what stays still, what alternates.
2. Write script/studio/moves/<slug>.json, starting from the closest existing move. Follow script/studio/GEMINI.md.
3. Run `script/studio/make.sh check <slug>` until every number is in range.
4. Run `script/studio/make.sh sheet <slug>`, open the picture and judge it as a strict coach. Fix and repeat,
   at most 3 rounds. If it is still wrong, leave it and say why.
5. For the ones that pass, run `script/studio/make.sh render <slug>`.

Rules: only create or edit files in script/studio/moves/. Do not use public/videos,
seven-minute-workout-excercise-catalog/ or tmp/seven/ as reference, and do not copy the cue text from the catalog.
Go by the exercise's name and how it is normally taught. Do not publish or commit.
End with a table: move, passed or not, anything I should look at.
```

### 3. Second opinion (Gemini app; attach the sheet)

```
These are six frames of a looping animation of the exercise "<name>", read left to right, top to bottom.
Act as a strict strength coach and animation reviewer. List only real faults: a joint bending the wrong way,
hands or feet floating or sinking, anything passing through the body, the floor or a chair, the wrong movement
for this exercise, a pose that would hurt a real person, a jump between the last frame and the first.
For each: the frame number, what is wrong, and how to fix it in plain words. If there is no fault, answer PASS.
```
(Send a picture rather than the video: Gemini samples video at about one frame a second.)

### 4. Restyle test (Gemini app, Create video; attach one rendered mp4)

```
Re-render this clip as a polished animated film shot: richer lighting, materials, skin, hair and fabric.
Keep the motion, timing, camera, framing, character and colors exactly the same. No added objects, text or sound.
```
Watch for changed anatomy, a loop that no longer joins, a frame that is no longer square, and Google's invisible
watermark. It uses a lot of the plan's allowance.
