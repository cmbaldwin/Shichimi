# Joints and muscles for the exercise clips

A working reference for posing and checking the studio figure.

## Joints

Ranges are the CDC study's means for males aged 20 to 44, in degrees
([Joint Range of Motion Study](https://archive.cdc.gov/www_cdc_gov/ncbddd/jointrom/index.html)).
A dash means that page was not the source for a figure, so none is given.

| Joint | Moves | Range | Rig bones | In the rig now |
|---|---|---|---|---|
| Hip | flex, extend, abduct, rotate | flex 130, extend 17 | thigh | yes, knee direction kept within the body's reach |
| Knee | flex, extend | flex 138, extend 1 | calf | yes |
| Ankle | dorsiflex, plantarflex | dorsi 13, plantar 55 | foot | yes, one axis at a time |
| Toes | flex | - | ball | one bone for all toes |
| Shoulder | flex, abduct, rotate | flex 169 | clavicle, upperarm | no shoulder blade |
| Elbow | flex, extend | flex 145, extend 1 | lowerarm | yes |
| Forearm | pronate, supinate | 77, 85 | lowerarm, hand | half the twist, no twist bone |
| Wrist | flex, deviate | - | hand | yes |
| Spine | flex, extend, twist, side bend | - | spine_01 to 03 | three segments for 17 vertebrae |
| Neck | flex, twist | - | neck_01, Head | two segments |
| Fingers | flex, spread | - | 3 per finger | yes |

## Muscles that show in the three test moves

From general exercise anatomy, not measured for these clips. Burpees are described as full body by
[Cleveland Clinic](https://health.clevelandclinic.org/how-to-do-burpee/).

| Move | Driving | Holding steady |
|---|---|---|
| High knees | hip flexors, quadriceps, calves | abdominals, glutes of the standing leg |
| Mountain climbers | hip flexors, quadriceps | chest, front shoulders, triceps, abdominals, glutes |
| Burpees | quadriceps, glutes, hamstrings, calves, chest, triceps | abdominals, lower back, shoulders |

## Where to get more

- [OpenSim full body model](https://simtk.org/home/full_body): 37 degrees of freedom and 80 lower-limb
  muscles (the upper body has no muscles in it). Check its terms before shipping anything derived from it.
- MakeHuman's default rig (in mpfb2, CC0): 163 bones, with twist bones, separate toes and a face.
  The studio uses the 53-bone game rig today.

## What would make movement look more real, in order

1. Twist bones for the upper arm, forearm and thigh (from the default rig).
2. A shoulder blade that moves with the arm.
3. Corrective shapes at the knee, hip and armpit for deep bends.
4. Muscle flex driven by the pose.

`joints.py` flags knees and elbows bent the wrong way, over-bent joints and limbs that fold mid-move.
