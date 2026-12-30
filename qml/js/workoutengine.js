/*
 * workoutengine.js - WorkoutCounter session state machine.
 *
 * Pure JavaScript (ES5), no Qt dependencies, so it can be unit tested
 * outside QML (see tests/test_engine.py).
 *
 * Session structure:
 *   initial (optional, 0 = skip) -> (exercise -> rest) x reps -> complete
 * The session ends immediately after the LAST exercise period;
 * no rest period follows the final repetition.
 *
 * The engine is driven by explicit timestamps: the QML side owns a Timer
 * and calls tick(now) with Date.now(). All durations are in seconds,
 * all timestamps in milliseconds.
 *
 * Handlers (all optional):
 *   onPhaseEnter(phase, rep, durationSec) - a new phase began
 *   onComplete()                          - the session finished
 *   onError(message)                      - start() rejected a config
 */

var PHASE_IDLE = "idle";
var PHASE_INITIAL = "initial";
var PHASE_EXERCISE = "exercise";
var PHASE_REST = "rest";
var PHASE_COMPLETE = "complete";

var MAX_VALUE = 200;

/*
 * Validates a configuration object { initial, exercise, rest, reps }.
 * Returns an error message string, or null when the config is valid.
 * Ranges (FR9): initial 0-200, exercise 1-200, rest 0-200, reps 1-200.
 */
function validateConfig(cfg) {
    if (cfg === null || typeof cfg !== "object") {
        return "Missing configuration";
    }
    var fields = [
        ["initial", 0],
        ["exercise", 1],
        ["rest", 0],
        ["reps", 1]
    ];
    for (var i = 0; i < fields.length; i++) {
        var name = fields[i][0];
        var min = fields[i][1];
        var v = cfg[name];
        if (typeof v !== "number" || isNaN(v) || Math.floor(v) !== v) {
            return "Invalid value for " + name;
        }
        if (v < min || v > MAX_VALUE) {
            return name + " must be between " + min + " and " + MAX_VALUE;
        }
    }
    return null;
}

function createEngine(handlers) {
    handlers = handlers || {};

    var phase = PHASE_IDLE;
    var config = null;
    var rep = 0;          // current repetition, 1-based during exercise/rest
    var deadline = 0;     // timestamp (ms) at which the current phase ends
    var paused = false;
    var pausedRemaining = 0; // ms remaining when paused

    function emit(name, a, b, c) {
        if (typeof handlers[name] === "function") {
            handlers[name](a, b, c);
        }
    }

    function enterPhase(newPhase, newRep, now, durationSec) {
        phase = newPhase;
        rep = newRep;
        deadline = now + durationSec * 1000;
        emit("onPhaseEnter", phase, rep, durationSec);
    }

    function startExercise(newRep, now) {
        enterPhase(PHASE_EXERCISE, newRep, now, config.exercise);
    }

    /* Advance one or more phases whose deadline has passed. */
    function advance(now) {
        var guard = 0;
        while (now >= deadline && guard < 1000) {
            guard++;
            if (phase === PHASE_INITIAL) {
                startExercise(1, now);
            } else if (phase === PHASE_EXERCISE) {
                if (rep >= config.reps) {
                    // Last repetition done: complete immediately,
                    // no trailing rest period.
                    phase = PHASE_COMPLETE;
                    rep = config.reps;
                    emit("onComplete");
                    return;
                } else if (config.rest > 0) {
                    enterPhase(PHASE_REST, rep, now, config.rest);
                } else {
                    startExercise(rep + 1, now);
                }
            } else if (phase === PHASE_REST) {
                startExercise(rep + 1, now);
            } else {
                return;
            }
        }
    }

    function isActive() {
        return phase !== PHASE_IDLE && phase !== PHASE_COMPLETE;
    }

    return {
        /* Start a session. Returns true on success, false on invalid config. */
        "start": function(cfg, now) {
            var err = validateConfig(cfg);
            if (err !== null) {
                emit("onError", err);
                return false;
            }
            config = {
                "initial": cfg.initial,
                "exercise": cfg.exercise,
                "rest": cfg.rest,
                "reps": cfg.reps
            };
            rep = 0;
            paused = false;
            pausedRemaining = 0;
            if (config.initial > 0) {
                enterPhase(PHASE_INITIAL, 0, now, config.initial);
            } else {
                startExercise(1, now);
            }
            return true;
        },

        /* Call regularly (e.g. every 100 ms) with the current timestamp. */
        "tick": function(now) {
            if (!isActive() || paused) {
                return;
            }
            if (now >= deadline) {
                advance(now);
            }
        },

        "pause": function(now) {
            if (!isActive() || paused) {
                return;
            }
            paused = true;
            pausedRemaining = Math.max(0, deadline - now);
        },

        "resume": function(now) {
            if (!paused) {
                return;
            }
            paused = false;
            deadline = now + pausedRemaining;
            pausedRemaining = 0;
        },

        "stop": function() {
            phase = PHASE_IDLE;
            config = null;
            rep = 0;
            paused = false;
            pausedRemaining = 0;
            deadline = 0;
        },

        /* Current state for UI binding. */
        "snapshot": function(now) {
            var remaining = 0;
            if (paused) {
                remaining = Math.max(0, Math.ceil(pausedRemaining / 1000));
            } else if (isActive()) {
                remaining = Math.max(0, Math.ceil((deadline - now) / 1000));
            }
            return {
                "phase": phase,
                "rep": rep,
                "reps": config !== null ? config.reps : 0,
                "remainingSeconds": remaining,
                "active": isActive(),
                "paused": paused
            };
        }
    };
}
