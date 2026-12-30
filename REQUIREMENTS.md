# WorkoutCounter — Requirements (v1)

## Problem

During workouts I lose count of repetitions (e.g. 50 squats) and I want to keep
my muscles under tension for controlled periods. This app, running on a Jolla
phone (Sailfish OS, Qt/QML), guides a workout with timers, counters and sound
signals so the phone can lie on the floor next to me while I exercise.

## Session structure

1. **Initial preparation period** — configurable, default 5 s, 0 = skip.
   Time to start the counter and put the phone down.
2. **Exercise period** — x seconds, configurable.
3. **Rest / return period** — y seconds, configurable; 0 = skip rest
   (continuous exercise).
4. Steps 2–3 are repeated **z times**. The session ends immediately after
   the last (z-th) exercise period — no rest period follows the final
   repetition.

## Functional requirements

| ID  | Requirement |
|-----|-------------|
| FR1 | Countdown displayed on screen during every period. |
| FR2 | Current repetition shown as "Rep N of Z" alongside the countdown. |
| FR3 | Audible beep at the end of each period. |
| FR4 | Two distinct tones: one for "start exercise", one for "start rest". |
| FR5 | Session end: distinct long beep/melody plus a "Workout complete" message on screen. |
| FR6 | Pause/resume and stop (abort) controls available mid-session. |
| FR7 | Display kept awake while a session runs (released when the app goes to the background); normal system behavior afterwards. |
| FR8 | x, y, z and the initial period are all configurable. |
| FR9 | Value ranges: x: 1–200 s, y: 0–200 s, z: 1–200 reps, initial: 0–200 s. |
| FR10 | 10 presets: the history of the 10 most recent distinct configurations. Presets must be unique (no duplicates in the list). |
| FR11 | Mute button silences all sounds. |
| FR12 | No vibration. |
| FR13 | Settings persistent between app launches. |
| FR14 | App name: WorkoutCounter. UI language: English for v1; all user-facing texts kept translation-ready (Dutch, German, French may be added later). |
| FR15 | Portrait orientation only. |

## Decisions log

- Rep count **and** countdown are both shown — this directly addresses the
  original forgetfulness problem.
- The initial period is configurable (default 5 s) rather than fixed.
- Distinct tones per phase because the phone lies on the floor and the screen
  is not visible during exercise.
- y = 0 is allowed and skips the rest period (continuous-tension use case);
  x and z have minimum 1 because zero is meaningless there.
- The session ends immediately after the z-th exercise period; the final
  rest period is skipped (decided after construction of the engine).
- Presets are simply the deduplicated history of the last 10 used
  configurations — no separate preset management UI.
- A mute button is used instead of silent-mode detection.
- English only for v1, with texts structured for later translation.
