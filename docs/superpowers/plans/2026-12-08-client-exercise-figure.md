# Client exercise figure

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Each of the 30 exercises plays on the user's device as a Three.js figure whose feet and hands stay on the floor or the prop, with a clothed body, and the Seven source mp4 for that slug is deleted once the contact sheet passes.

**Architecture:** Keep the motion YAML as the source of truth. Add foot and hand targets so a limb can be locked to the floor or the chair seat while the rest of the body moves. Solve those with two-bone IK in `mannequin.js`. A dev contact report fails the exercise if a sole or palm enters the chair, the wall, or the floor. Swap the painted Quaternius body for a clothed CC0 glTF only after the first chair exercise passes on the current body. `StageFigure` already uses the canvas when `Exercise#video` is nil, so deleting `public/videos/<slug>.mp4` is the switch.

**Tech stack:** Rails 8.1, vendored three.js r170, motion YAML, Minitest, the existing `/dev/motion/<slug>` sheet. No new gems. No video model, no SAM refit, no Blender batch.

## Global constraints

- Do not rename `Exercise`, motion keys, or `Workout#timeline`.
- Mobile-first, 375px. One live WebGL canvas per page. Lists stay on thumbnails.
- Vendored JS only. Never pin a CDN.
- Kamal secrets only. No Rails credentials.
- The Seven source mp4 stays until that slug's contact check passes. Do not bring back Imagine, Vork, Mixamo, or the Cycles refit.
- `prop: chair` is the box in `Mannequin#buildProps`: seat top at 0.45 m, seat 0.44 × 0.42, centred on `prop_at` (default `[0, -0.45]`). `prop: wall` is the 1.2 × 1.7 plane.
- A foot path is a polyline of targets. In-betweens are checked, not just keys.

---

### Task 1: Contact report on the dev sheet

**Files:**
- Modify: `app/javascript/mannequin.js` (export `contactReport(motion, samples)`)
- Modify: the development motion sheet controller/view that renders `/dev/motion/:slug`
- Test: `test/controllers/dev_motion_contact_test.rb` (new)

**Interfaces:**
- Produces: `contactReport(motion, samples = 24)` returns `{ max_penetration_m, hits: [{ t, part, depth_m }] }`. Parts are `lheel`, `ltoe`, `rheel`, `rtoe`, `lhand`, `rhand`. Depth is how far that marker is inside the floor (y < 0), the chair boxes, or the wall box. Outside is 0.

- [ ] **Step 1: Write the failing request test**

The dev route is development-only. In the test, set `Rails.env` consideration by calling the same method the sheet will call is not available from Ruby. Instead assert the sheet HTML once the action assigns it. Look up the existing dev motion route and action first; do not invent a second route.

```ruby
test "step_up contact report is on the sheet" do
  get "/dev/motion/step_up"
  assert_response :success
  assert_select "[data-contact-max]"
end
```

Run: `bin/rails test test/controllers/dev_motion_contact_test.rb`
Expected: fail, no `data-contact-max`.

- [ ] **Step 2: Implement the report**

Sample `samples` times across `motion.tempo`. Pose the rig. For each marker, compute metres inside any prop box or below y = 0. Put the worst depth on the sheet root as `data-contact-max`. This task only reports. Do not change poses yet. The current step-up is expected to fail the number. Record the number in the test output.

- [ ] **Step 3: Commit**

```bash
git add app/javascript/mannequin.js app/views app/controllers test/controllers/dev_motion_contact_test.rb
git commit -m "Report foot and hand penetration on the motion sheet"
```

### Task 2: Foot targets and two-bone IK

**Files:**
- Modify: `app/javascript/mannequin.js` (`pose`, grounding)
- Modify: `config/catalog/motions/step_up.yml`
- Test: extend `test/controllers/dev_motion_contact_test.rb`

**Interfaces:**
- Consumes: `contactReport`
- Produces: a key may set `lfoot` / `rfoot` / `lhand` / `rhand` to `{ on: floor | seat | wall, clear: <metres> }`. `on: seat` puts the sole on the seat top, inside the seat footprint. `clear` is the extra height above that surface while the foot is traveling (the lip of the chair). The other leg's hip and knee are solved by two-bone IK. `air` must not lift a foot that has a target.

- [ ] **Step 1: Extend the test**

```ruby
test "step_up sole stays out of the chair" do
  get "/dev/motion/step_up"
  assert_select "[data-contact-max=?]", "0"
end
```

Expected: FAIL. The trail foot enters the seat.

- [ ] **Step 2: Author the step-up path**

One foot stays on the floor. The other foot goes floor → above the front lip (`clear` about 0.08 m) → sole flat on the seat → back the same way. The knee passes in front of the seat, not through it. Then the legs swap (`mirror: true` already). Match the cues in `config/catalog/exercises.yml`: whole foot on the chair, drive through the heel, stand tall, step back down. This is the one-foot step-up, not the Seven "stand with both feet on the seat" clip.

- [ ] **Step 3: Screenshot `/dev/motion/step_up` at 1400×1060 and read the frames.** The trail foot is outside the box on every cell, including the in-betweens. `data-contact-max` is 0.

- [ ] **Step 4: Commit**

```bash
git commit -m "Keep the step-up foot on the seat and out of the chair"
```

### Task 3: Play step-up from the canvas and drop its mp4

**Files:**
- Delete: `public/videos/step_up.mp4`, `public/videos/step_up.webp`
- Modify: `test/models/exercise_video_test.rb` (`SOURCE` loses `step_up`, `NO_SOURCE` gains it)
- Modify: `app/javascript/stage_figure.js` only if the workout player does not already call `setSpeed` on the mannequin when there is no video. It does. Do not add a code path.

- [ ] **Step 1: Move `step_up` to `NO_SOURCE` and delete the two files.**

- [ ] **Step 2: Run `bin/rails test test/models/exercise_video_test.rb`.** Expected: pass.

- [ ] **Step 3: Open `/exercises/step_up` and a workout that contains step-ups.** The page shows the canvas, not a `<video>`. Drag rotates the figure. Play starts the loop. The chair stays put when the lead leg swaps. Confirm on a 390px-wide viewport and a desktop viewport.

- [ ] **Step 4: Commit and deploy with `bin/kamal deploy`.**

### Task 4: Repeat for the other prop exercises, then the rest

Same loop as Tasks 2 and 3. One exercise per commit. Do not start the next slug until `data-contact-max` is 0 and the sheet has been looked at.

Order, worst contact first:

1. `tricep_dip` (hands on the seat, feet on the floor)
2. `wall_sit` (back on the wall, feet on the floor)
3. `pike_push_up`, `push_up`, `knee_push_up`, `shoulder_taps`, `inchworm`, `plank` (hands planted, body a straight line)
4. `burpees`, `mountain_climbers` (hands stay planted while the feet move)
5. Floor holds: `glute_bridge`, `crunch`, `bicycle_crunch`, `dead_bug`, `bird_dog`, `superman`, `side_plank`
6. Standing: `squat`, `sumo_squat`, `lunge`, `lateral_lunge`, `squat_jumps`, `skater_hops`, `jumping_jacks`, `high_knees`, `calf_raise`, `shadow_boxing`, `push_up_rotation`, `standing_knee_crunch`

`knee_push_up`, `dead_bug`, `bird_dog`, and `standing_knee_crunch` have no mp4. They still get a contact pass. Their motions are thin or missing. Author the keys. Do not borrow a Seven clip that is a different exercise.

For each slug the acceptance is the same: `data-contact-max` is 0, the sheet shows the cue from `exercises.yml`, then delete that slug's mp4 and webp and update `SOURCE`.

### Task 5: Clothed body, after step-up and the dips pass

**Files:**
- Replace: `app/assets/models/mannequin.glb` only when the new file is CC0, rigged, and already wearing a shirt, shorts, and shoes
- Modify: `app/javascript/mannequin.js` bone map (`DRIVE`) if the bone names differ
- Modify: `app/assets/models/CREDITS.md`
- Keep the current GLB in git history. Do not delete it until the new one passes the step-up sheet.

**Interfaces:**
- The retarget stays "rig segment world rotation × rest offset measured in T-pose". Do not change motion YAML to fit the new skeleton.
- `users.figure` (`male` / `female`) selects which GLB to load. One file each. Same bone contract, or one map per file.

- [ ] **Step 1: Choose the bodies before downloading.** Prefer the Quaternius clothed CC0 characters (Universal Base or the modular men/women pack) over any generated mesh. Reject a model with no shoes, no license file, or a non-commercial license. Record the URL and license in `CREDITS.md`.

- [ ] **Step 2: Load it behind the existing retarget.** Run the step-up sheet. If the sole floats or the hand misses the floor, fix marker offsets, not the motion file.

- [ ] **Step 3: Screenshot `/exercises/step_up` at 390px and at desktop width.** The shirt has a hem, the shoes have a sole, and the foot is still on the seat.

- [ ] **Step 4: Commit.** Do not deploy a body that fails Task 2's contact number.

### Task 6: Stop the old render paths from being the default

**Files:**
- Modify: `script/grok/README.md`, `script/vork/README.md`, `script/seven/README.md` — a line at the top: these scripts are retired; the figure is `mannequin.js` plus the motion file.

Do not delete the scripts in this task. They document why the refit copied a foot through the chair (`fit.py` averages penetration and never pins a moving foot).

## Self-review

- The shipped bug (trail foot inside the chair) is Task 2, checked by Task 1's number, and shown to users in Task 3.
- A better-looking model is Task 5, after contact, so a new mesh cannot hide a bad path.
- Browser rendering is the existing `StageFigure` canvas, turned on by deleting the mp4. No on-device video generation.
- Four exercises with no source clip are in Task 4 and are not given a borrowed cartoon.
- `data-contact-max` is the string `"0"` from the DOM. Format the attribute with `toFixed` only if the test matches that format. Pick one format in Task 1 and use it in Task 2.
