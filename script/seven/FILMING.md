# Filming your own moves

This replaces the Seven recordings as the motion source. Nothing here has been run on real footage yet, so
film **one move first** (`own-triceps-dips`) and check the QA sheet before filming the rest.

## Set up once

- Phone on a tripod, **main 1x lens**, about 3 m away, lens at chest height, tilted down about 9° (a level app shows it).
  A different tilt is fine if you pass it: `FIT_ARGS="--pitch <degrees>"`.
- Landscape, 1080p, **60 fps**, HDR off. Lock focus and exposure (long-press on iPhone).
- Plain wall, floor clear, even light from the front. No one else and no pets in frame.
- Fitted clothes that differ clearly in colour from the wall and floor. Hair tied back.
- **Film 3 seconds of the empty room first** (no chair, no you). That is the plate the mask is cut against.
  Re-film it whenever the tripod or the light moves.

## Each move

Start in position, do 4 or 5 steady reps at the pace the app should show, hold still for a second at the end.
Keep hands, feet and head inside the middle square of the picture the whole time. For holds, stay 6 seconds.

Angles: **front** faces the lens, **45°** is turned halfway, **side-front** is mostly side on, turned a little
toward the lens, **side** is side on.

| Clip name | Angle | Prop | Watch for |
|---|---|---|---|
| `own-jumping-jacks` | front | - | arms reach overhead, soft knees on landing |
| `own-high-knees-running-in-place` | 45° | - | knee to hip height, opposite arm drives |
| `own-mountain-climbers` | side | - | hands under shoulders, hips level |
| `own-burpees` | 45° to side | - | full plank in the middle, jump at the top |
| `own-plie-squat-jumps` | 45° | - | land quietly, knees over toes |
| `own-lateral-skaters` | front | - | stick each landing on one foot |
| `own-step-ups` | side-front | chair | whole foot on the seat, chair against a wall |
| `own-shadow-boxing` | 45° to side | - | fists back to the chin each punch |
| `own-squats` | 45° | - | heels down, hips back |
| `own-wall-sit` | side | wall | thighs level, whole back on the wall |
| `own-lunges` | side-front | - | both knees near 90°, back upright |
| `own-lateral-lunges` | front | - | trailing leg straight, foot flat |
| `own-bridge-pose` | side | - | ribs down, straight line knee to shoulder |
| `own-calf-raises` | 45° | - | full height, slow down |
| `own-plie-squats` | front | - | toes out, knees follow toes |
| `own-push-ups` | side-front | - | body one straight line |
| `own-knee-push-ups` | side-front | - | straight line knees to head |
| `own-triceps-dips` | side-front | chair | elbows point back, stop near 90° |
| `own-push-ups-with-rotation` | 45° | - | hips and shoulders turn together |
| `own-pike-push-ups` | side-front | - | head goes forward of the hands |
| `own-shoulder-taps` | 45° | - | hips do not rock |
| `own-hand-walkouts` | side-front | - | walk out to a full plank and back |
| `own-crunches` | side-front | - | shoulder blades just off the floor |
| `own-plank` | side-front | - | elbows under shoulders, no sag |
| `own-side-plank` | front | - | one side only, the app mirrors it |
| `own-supine-bicycles` | side-front | - | slow, elbow toward opposite knee |
| `own-dead-bug` | side | - | lower back stays on the floor |
| `own-bird-dog` | side-front | - | opposite arm and leg, level hips |
| `own-supermans` | side | - | lift chest and thighs a little, neck long |
| `own-standing-knee-crunch` | 45° | - | elbows meet the knee, stand tall |

## Turn footage into videos

Crop to a square at 60 fps (both the same way, or the mask fails):

```sh
mkdir -p own-footage   # gitignored: never commit footage of people
ffmpeg -i IMG_0001.MOV -vf "crop=ih:ih,scale=720:720,fps=60" -an own-footage/own-triceps-dips.mov
ffmpeg -i IMG_0000.MOV -vf "crop=ih:ih,scale=720:720" -frames:v 1 own-footage/plate.png
```

Then the usual pipeline on the laptop, with the studio look:

```sh
CAT=own-footage script/seven/batch.sh own-triceps-dips
CAT=own-footage TAG=pop RENDER_ARGS="--studio --no-subsurf" script/seven/style.sh own-triceps-dips
TAG=pop script/seven/to_public.sh tricep_dip=own-triceps-dips
```

`to_public.sh` writes a preview under `tmp/deploy_preview/videos/{male,female}/`. A file in
`public/videos/<figure>/` wins over the shared one in the app. `FIGURE=female` works as before. The other (male)
figure takes the body shape of whoever was filmed.

All 30 app moves, once they are filmed:

```sh
TAG=pop script/seven/to_public.sh jumping_jacks=own-jumping-jacks high_knees=own-high-knees-running-in-place mountain_climbers=own-mountain-climbers burpees=own-burpees squat_jumps=own-plie-squat-jumps skater_hops=own-lateral-skaters step_up=own-step-ups shadow_boxing=own-shadow-boxing squat=own-squats wall_sit=own-wall-sit lunge=own-lunges lateral_lunge=own-lateral-lunges glute_bridge=own-bridge-pose calf_raise=own-calf-raises sumo_squat=own-plie-squats push_up=own-push-ups knee_push_up=own-knee-push-ups tricep_dip=own-triceps-dips push_up_rotation=own-push-ups-with-rotation pike_push_up=own-pike-push-ups shoulder_taps=own-shoulder-taps inchworm=own-hand-walkouts crunch=own-crunches plank=own-plank side_plank=own-side-plank bicycle_crunch=own-supine-bicycles dead_bug=own-dead-bug bird_dog=own-bird-dog superman=own-supermans standing_knee_crunch=own-standing-knee-crunch
```

## What this does not do yet

Fitted renders use the MHR body with painted clothes and bare feet. They get the new set, lights, colours and
camera swing, but not the separate clothes, shoes and hair of `script/studio/figure.py`.
