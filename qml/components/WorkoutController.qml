import QtQuick 2.0
import QtMultimedia 5.0
import Nemo.KeepAlive 1.2
import "../js/workoutengine.js" as WorkoutEngine

/*
 * WorkoutController - owns the workout engine, the persistent settings,
 * the preset history, the sounds and the display-blanking prevention.
 *
 * Invisible item (0x0); instantiate once in the main window and pass the
 * instance to pages as the `workoutController` property.
 *
 * Covers requirements:
 *   FR3/FR4/FR5  sounds for phase transitions and completion
 *   FR7          display kept awake during a session
 *   FR8/FR9/FR13 configurable, persistent settings
 *   FR10         preset history (10 most recent distinct configurations)
 *   FR11         mute button support
 */
Item {
    id: controller
    visible: false
    width: 0
    height: 0

    // --- Persistent settings (FR8, FR9, FR13) ---
    property int initialDuration: 5    // seconds, 0 = skip
    property int exerciseDuration: 30  // seconds
    property int restDuration: 15      // seconds, 0 = skip rest
    property int repetitions: 10
    property bool muted: false
    property var presets: []           // array of {initial, exercise, rest, reps}

    // --- Session state mirrored from the engine for UI bindings ---
    property string phase: "idle"      // idle|initial|exercise|rest|complete
    property int currentRep: 0
    property int totalReps: 0
    property int remainingSeconds: 0
    property bool sessionActive: false
    property bool paused: false
    property bool appActive: true   // bound to the window's applicationActive

    signal workoutCompleted
    signal configError(string message)

    property var engine: null

    // --- FR7: keep the display awake while a session runs.
    // Released when the app goes to the background to save battery. ---
    DisplayBlanking {
        preventBlanking: controller.sessionActive && controller.appActive
    }

    // --- FR3/FR4/FR5: transition and completion sounds ---
    SoundEffect {
        id: exerciseSound
        source: "qrc:/sounds/exercise.wav"
    }
    SoundEffect {
        id: restSound
        source: "qrc:/sounds/rest.wav"
    }
    SoundEffect {
        id: completeSound
        source: "qrc:/sounds/complete.wav"
    }

    Storage {
        id: storage
    }

    // Debounced settings save (sliders fire many changes while dragged)
    Timer {
        id: saveTimer
        interval: 500
        onTriggered: controller.saveSettings()
    }

    // Drives the engine while a session is running (100 ms resolution)
    Timer {
        id: tickTimer
        interval: 100
        repeat: true
        running: controller.sessionActive && !controller.paused
        onTriggered: {
            controller.engine.tick(Date.now())
            controller.refresh()
        }
    }

    onInitialDurationChanged: saveTimer.restart()
    onExerciseDurationChanged: saveTimer.restart()
    onRestDurationChanged: saveTimer.restart()
    onRepetitionsChanged: saveTimer.restart()
    onMutedChanged: saveTimer.restart()

    Component.onCompleted: {
        engine = WorkoutEngine.createEngine({
            onPhaseEnter: function(phase, rep, durationSec) {
                controller.handlePhaseEnter(phase, rep)
            },
            onComplete: function() {
                controller.handleComplete()
            },
            onError: function(message) {
                controller.configError(message)
            }
        })
        loadSettings()
        refresh()
    }

    // --- Session control (FR6) ---

    function startWorkout() {
        var cfg = {
            "initial": initialDuration,
            "exercise": exerciseDuration,
            "rest": restDuration,
            "reps": repetitions
        }
        var ok = engine.start(cfg, Date.now())
        if (ok) {
            rememberPreset(cfg)
            refresh()
        }
        return ok
    }

    function pauseResume() {
        if (engine === null || !sessionActive) {
            return
        }
        if (paused) {
            engine.resume(Date.now())
        } else {
            engine.pause(Date.now())
        }
        refresh()
    }

    function stopWorkout() {
        if (engine === null) {
            return
        }
        engine.stop()
        refresh()
    }

    function toggleMute() {
        muted = !muted
    }

    // --- Engine event handling ---

    function refresh() {
        if (engine === null) {
            return
        }
        var s = engine.snapshot(Date.now())
        phase = s.phase
        currentRep = s.rep
        totalReps = s.reps
        remainingSeconds = s.remainingSeconds
        sessionActive = s.active
        paused = s.paused
    }

    function handlePhaseEnter(newPhase, rep) {
        refresh()
        if (muted) {
            return
        }
        if (newPhase === "exercise") {
            exerciseSound.play()
        } else if (newPhase === "rest") {
            restSound.play()
        }
    }

    function handleComplete() {
        refresh()
        if (!muted) {
            completeSound.play()
        }
        workoutCompleted()
    }

    // --- Presets (FR10): history of the 10 most recent distinct configs ---

    function presetKey(cfg) {
        return cfg.initial + "," + cfg.exercise + "," + cfg.rest + "," + cfg.reps
    }

    function rememberPreset(cfg) {
        var key = presetKey(cfg)
        var list = []
        for (var i = 0; i < presets.length; i++) {
            if (presetKey(presets[i]) !== key) {
                list.push(presets[i])
            }
        }
        list.unshift({
            "initial": cfg.initial,
            "exercise": cfg.exercise,
            "rest": cfg.rest,
            "reps": cfg.reps
        })
        presets = list.slice(0, 10)
        saveSettings()
    }

    function applyPreset(preset) {
        initialDuration = preset.initial
        exerciseDuration = preset.exercise
        restDuration = preset.rest
        repetitions = preset.reps
    }

    // --- Persistence (FR13) ---

    function saveSettings() {
        storage.setValue("initial", initialDuration)
        storage.setValue("exercise", exerciseDuration)
        storage.setValue("rest", restDuration)
        storage.setValue("reps", repetitions)
        storage.setValue("muted", muted ? "1" : "0")
        storage.setValue("presets", JSON.stringify(presets))
    }

    function loadSettings() {
        var v
        v = storage.getValue("initial")
        if (v !== null) {
            initialDuration = safeInt(v, initialDuration)
        }
        v = storage.getValue("exercise")
        if (v !== null) {
            exerciseDuration = safeInt(v, exerciseDuration)
        }
        v = storage.getValue("rest")
        if (v !== null) {
            restDuration = safeInt(v, restDuration)
        }
        v = storage.getValue("reps")
        if (v !== null) {
            repetitions = safeInt(v, repetitions)
        }
        v = storage.getValue("muted")
        if (v !== null) {
            muted = (v === "1")
        }
        v = storage.getValue("presets")
        if (v !== null) {
            try {
                var parsed = JSON.parse(v)
                if (parsed instanceof Array) {
                    presets = parsed
                }
            } catch (e) {
                presets = []
            }
        }
    }

    function safeInt(value, fallback) {
        var n = parseInt(value)
        return isNaN(n) ? fallback : n
    }
}
