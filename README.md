# WorkoutCounter

> **⚠️ Status: initial version — untested, may not work at all**
> This is an early implementation that has **never been built or run** on a
> device or emulator. The core logic is unit-tested, but the app itself is
> unverified and **may not work at all**. Use at your own risk.

Doing workouts at home is fairly simple. You do your situps, squads etc and you need te repeat it and hold a position for a certain period. But how to keep track? This vibe-code project is meant to create an app for my Jolla phone.

WorkoutCounter is a Sailfish OS app that guides interval workouts: a configurable
preparation period, then exercise/rest periods repeated a configurable number of
times, with on-screen countdowns, a repetition counter and distinct sound signals
— so the phone can lie on the floor next to you while you exercise.

See [REQUIREMENTS.md](REQUIREMENTS.md) for the full specification.

## Session flow

```
Preparation (0-200 s, default 5 s)
  → repeat z times:  Exercise (1-200 s)  →  Rest (0-200 s, 0 = skip)
  → Workout complete (long melody + message)
```

The session ends immediately after the last exercise period.

## Features

- Countdown + "Rep N of Z" on screen during every period
- Distinct tones for exercise start vs rest start; completion melody
- Pause/resume and stop during a session
- Display kept awake while a session runs (released in background)
- Mute button
- 10 presets: history of the most recent distinct configurations
- Settings persisted between launches
- Portrait only, English UI (translation-ready via `qsTr`)

## Project layout

```
qml/harbour-workoutcounter.qml     main window
qml/pages/MainPage.qml             settings, presets, start
qml/pages/WorkoutPage.qml          running session (countdown, reps, controls)
qml/components/WorkoutController.qml  engine driver, settings, sounds, blanking
qml/components/Storage.qml         persistent key-value storage (SQLite)
qml/js/workoutengine.js            session state machine (pure JS, unit tested)
sounds/                            generated WAV tones (tools/generate_sounds.py)
icons/                             generated PNG icons (tools/generate_icons.py)
tests/test_engine.py               engine unit tests (dukpy-based)
tools/                             asset generators + QML sanity check
rpm/                               RPM packaging spec
translations/                      translation source (lupdate/lrelease in SDK)
```

## Building

Build with the Sailfish SDK (Qt Creator with the Sailfish OS build engine):

1. Open `harbour-workoutcounter.pro` in the Sailfish SDK.
2. Build the RPM for your device/ emulator target and deploy.

The app uses only harbour-allowed QML imports: `Sailfish.Silica 1.0`,
`QtMultimedia 5.0`, `QtQuick.LocalStorage 2.0`, `Nemo.KeepAlive 1.2`.

To add a translation (e.g. Dutch), run `lupdate` on the project to create
`translations/harbour-workoutcounter-nl.ts`, translate it, then enable
`sailfishapp_i18n` and list the file in `TRANSLATIONS` in
`harbour-workoutcounter.pro` (see the comments there).

## Testing

The session state machine is plain JavaScript and is unit tested outside QML:

```sh
pip install dukpy
python3 tests/test_engine.py     # 41 assertions on the engine
python3 tools/check_qml.py       # lightweight QML syntax sanity check
```

Regenerate assets with:

```sh
python3 tools/generate_sounds.py
python3 tools/generate_icons.py
```

## Known limitations / possible future work

- No custom app cover (default cover is shown).
- If the app is backgrounded mid-session the timer keeps running on wall-clock
  time; on return, the current phase restarts with its full duration rather
  than catching up missed phases (avoids bursts of beeps).
- Navigating back from the workout page aborts the session.
- UI is English only for now; Dutch/German/French can be added via the
  translations directory.
