#!/usr/bin/env python3
"""Unit tests for qml/js/workoutengine.js.

The engine is plain ES5 JavaScript, so these tests run it in an embedded
JS engine (dukpy, which bundles duktape) without needing Qt or QML.

Usage:
    pip install dukpy
    python3 tests/test_engine.py
"""

import json
import os
import sys

try:
    import dukpy
except ImportError:
    sys.exit("dukpy is required: pip install dukpy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE_PATH = os.path.join(ROOT, "qml", "js", "workoutengine.js")

with open(ENGINE_PATH, "r", encoding="utf-8") as f:
    ENGINE_SRC = f.read()

PASS = 0
FAIL = 0
FAILURES = []


def check(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print("PASS  %s" % name)
    else:
        FAIL += 1
        FAILURES.append(name)
        print("FAIL  %s  %s" % (name, detail))


def run_js(code):
    """Evaluate engine source + code in a fresh JS interpreter.

    `code` must end with an expression that JSON.stringify-able.
    Returns the parsed JSON value.
    """
    interp = dukpy.JSInterpreter()
    interp.evaljs(ENGINE_SRC)
    out = interp.evaljs(code)
    return json.loads(out)


def make_engine_js():
    return """
    var events = [];
    var e = createEngine({
        onPhaseEnter: function(phase, rep, dur) {
            events.push(["enter", phase, rep, dur]);
        },
        onComplete: function() { events.push(["complete"]); },
        onError: function(msg) { events.push(["error", msg]); }
    });
    function snap(t) { return e.snapshot(t); }
    function log() { return JSON.stringify({ events: events }); }
    """


# ---------------------------------------------------------------- validate

def test_validate_config():
    def v(cfg_js):
        # run_js preloads the engine source, so validateConfig is in scope
        return run_js("JSON.stringify(validateConfig(%s));" % cfg_js)

    check("valid default config accepted",
          v("{initial:5, exercise:30, rest:15, reps:10}") is None)
    check("zero initial accepted", v("{initial:0, exercise:30, rest:15, reps:10}") is None)
    check("zero rest accepted", v("{initial:5, exercise:30, rest:0, reps:10}") is None)
    check("max values accepted", v("{initial:200, exercise:200, rest:200, reps:200}") is None)
    check("reps=0 rejected", v("{initial:5, exercise:30, rest:15, reps:0}") is not None)
    check("exercise=0 rejected", v("{initial:5, exercise:0, rest:15, reps:10}") is not None)
    check("negative rejected", v("{initial:-1, exercise:30, rest:15, reps:10}") is not None)
    check("over 200 rejected", v("{initial:5, exercise:201, rest:15, reps:10}") is not None)
    check("non-integer rejected", v("{initial:5, exercise:30.5, rest:15, reps:10}") is not None)
    check("missing field rejected", v("{initial:5, exercise:30, rest:15}") is not None)
    check("null config rejected", v("null") is not None)


# ---------------------------------------------------------------- flow

def test_full_session_flow():
    code = make_engine_js() + """
    e.start({initial:5, exercise:10, rest:5, reps:3}, 0);
    var s0 = snap(0);
    e.tick(4999);  var s1 = snap(4999);
    e.tick(5000);  var s2 = snap(5000);
    e.tick(14999); var s3 = snap(14999);
    e.tick(15000); var s4 = snap(15000);
    e.tick(20000); var s5 = snap(20000);
    e.tick(30000); var s6 = snap(30000);
    e.tick(35000); var s7 = snap(35000);
    e.tick(44999); var s8 = snap(44999);
    e.tick(45000); var s9 = snap(45000);
    e.tick(50000); var s10 = snap(50000);
    JSON.stringify({events: events, snaps: [s0,s1,s2,s3,s4,s5,s6,s7,s8,s9,s10]});
    """
    r = run_js(code)
    ev = r["events"]
    sn = r["snaps"]

    expected_events = [
        ["enter", "initial", 0, 5],
        ["enter", "exercise", 1, 10],
        ["enter", "rest", 1, 5],
        ["enter", "exercise", 2, 10],
        ["enter", "rest", 2, 5],
        ["enter", "exercise", 3, 10],
        ["complete"],
    ]
    check("full flow: exact phase event sequence", ev == expected_events,
          "got %s" % json.dumps(ev))

    check("t=0: initial phase, 5s remaining",
          sn[0]["phase"] == "initial" and sn[0]["remainingSeconds"] == 5
          and sn[0]["active"] and not sn[0]["paused"])
    check("t=4999: still initial, 1s remaining",
          sn[1]["phase"] == "initial" and sn[1]["remainingSeconds"] == 1)
    check("t=5000: exercise rep 1 of 3, 10s remaining",
          sn[2]["phase"] == "exercise" and sn[2]["rep"] == 1
          and sn[2]["reps"] == 3 and sn[2]["remainingSeconds"] == 10)
    check("t=14999: exercise rep 1, 1s remaining",
          sn[3]["phase"] == "exercise" and sn[3]["remainingSeconds"] == 1)
    check("t=15000: rest rep 1, 5s remaining",
          sn[4]["phase"] == "rest" and sn[4]["rep"] == 1
          and sn[4]["remainingSeconds"] == 5)
    check("t=20000: exercise rep 2",
          sn[5]["phase"] == "exercise" and sn[5]["rep"] == 2)
    check("t=30000: rest rep 2",
          sn[6]["phase"] == "rest" and sn[6]["rep"] == 2)
    check("t=35000: exercise rep 3 (final)",
          sn[7]["phase"] == "exercise" and sn[7]["rep"] == 3)
    check("t=44999: final exercise, 1s remaining",
          sn[8]["phase"] == "exercise" and sn[8]["remainingSeconds"] == 1)
    check("t=45000: complete, inactive",
          sn[9]["phase"] == "complete" and not sn[9]["active"]
          and sn[9]["remainingSeconds"] == 0)
    check("t=50000: stays complete, no further events",
          sn[10]["phase"] == "complete" and len(ev) == len(expected_events))


def test_no_rest_after_final_rep():
    code = make_engine_js() + """
    e.start({initial:0, exercise:10, rest:5, reps:1}, 0);
    e.tick(10000);
    JSON.stringify({events: events, snap: snap(10000)});
    """
    r = run_js(code)
    check("single rep: exercise -> complete, no rest",
          r["events"] == [["enter", "exercise", 1, 10], ["complete"]],
          "got %s" % json.dumps(r["events"]))
    check("single rep: snapshot complete",
          r["snap"]["phase"] == "complete" and not r["snap"]["active"])


def test_zero_rest_skips_rest():
    code = make_engine_js() + """
    e.start({initial:0, exercise:10, rest:0, reps:3}, 0);
    e.tick(10000); var s1 = snap(10000);
    e.tick(20000); var s2 = snap(20000);
    e.tick(30000); var s3 = snap(30000);
    JSON.stringify({events: events, snaps: [s1, s2, s3]});
    """
    r = run_js(code)
    check("rest=0: continuous exercise, no rest events",
          r["events"] == [
              ["enter", "exercise", 1, 10],
              ["enter", "exercise", 2, 10],
              ["enter", "exercise", 3, 10],
              ["complete"],
          ], "got %s" % json.dumps(r["events"]))
    check("rest=0: rep advances directly",
          [s["rep"] for s in r["snaps"]] == [2, 3, 3]
          and r["snaps"][2]["phase"] == "complete")


def test_zero_initial_starts_immediately():
    code = make_engine_js() + """
    e.start({initial:0, exercise:10, rest:5, reps:2}, 1000);
    JSON.stringify({events: events, snap: snap(1000)});
    """
    r = run_js(code)
    check("initial=0: first event is exercise rep 1",
          r["events"][0] == ["enter", "exercise", 1, 10])
    check("initial=0: active immediately with full duration",
          r["snap"]["phase"] == "exercise" and r["snap"]["remainingSeconds"] == 10)


# ---------------------------------------------------------------- control

def test_pause_resume():
    code = make_engine_js() + """
    e.start({initial:5, exercise:10, rest:5, reps:2}, 0);
    e.tick(2000);
    e.pause(2000);
    var sPaused = snap(2000);
    e.tick(9000);            // tick while paused: must not advance
    var sStillPaused = snap(9000);
    var eventsWhilePaused = events.length;
    e.resume(10000);
    var sResumed = snap(10000);
    e.tick(12999); var sBefore = snap(12999);
    e.tick(13000); var sAfter = snap(13000);
    JSON.stringify({events: events, eventsWhilePaused: eventsWhilePaused,
                    snaps: [sPaused, sStillPaused, sResumed, sBefore, sAfter]});
    """
    r = run_js(code)
    sn = r["snaps"]
    check("pause: frozen with 3s remaining",
          sn[0]["paused"] and sn[0]["phase"] == "initial"
          and sn[0]["remainingSeconds"] == 3)
    check("pause: ticks ignored while paused",
          sn[1]["phase"] == "initial" and sn[1]["remainingSeconds"] == 3
          and r["eventsWhilePaused"] == 1)
    check("resume: countdown continues from remaining time",
          not sn[2]["paused"] and sn[2]["remainingSeconds"] == 3)
    check("resume: phase ends 3s after resume (t=13000)",
          sn[3]["phase"] == "initial" and sn[3]["remainingSeconds"] == 1
          and sn[4]["phase"] == "exercise" and sn[4]["rep"] == 1)


def test_stop():
    code = make_engine_js() + """
    e.start({initial:0, exercise:10, rest:5, reps:2}, 0);
    e.tick(3000);
    e.stop();
    var sStopped = snap(3000);
    e.tick(20000);
    var sLater = snap(20000);
    JSON.stringify({events: events, snaps: [sStopped, sLater]});
    """
    r = run_js(code)
    check("stop: back to idle, inactive",
          r["snaps"][0]["phase"] == "idle" and not r["snaps"][0]["active"]
          and r["snaps"][0]["rep"] == 0)
    check("stop: no further events after stop",
          r["snaps"][1]["phase"] == "idle" and len(r["events"]) == 1)


def test_stop_while_paused():
    code = make_engine_js() + """
    e.start({initial:0, exercise:10, rest:5, reps:2}, 0);
    e.pause(1000);
    e.stop();
    JSON.stringify({snap: snap(1000), events: events});
    """
    r = run_js(code)
    check("stop while paused: idle, not paused",
          r["snap"]["phase"] == "idle" and not r["snap"]["paused"]
          and not r["snap"]["active"])


def test_late_tick_advances_one_phase():
    """After a long suspension (e.g. app in background) a single tick must
    advance exactly one phase and restart its full duration, rather than
    firing a burst of catch-up transitions/beeps."""
    code = make_engine_js() + """
    e.start({initial:0, exercise:10, rest:5, reps:3}, 0);
    e.tick(100000);
    JSON.stringify({events: events, snap: snap(100000)});
    """
    r = run_js(code)
    check("late tick: exactly one transition",
          r["events"] == [["enter", "exercise", 1, 10], ["enter", "rest", 1, 5]],
          "got %s" % json.dumps(r["events"]))
    check("late tick: new phase gets its full duration from now",
          r["snap"]["phase"] == "rest" and r["snap"]["remainingSeconds"] == 5)


def test_invalid_config_rejected():
    code = make_engine_js() + """
    var ok = e.start({initial:5, exercise:0, rest:15, reps:10}, 0);
    JSON.stringify({ok: ok, events: events, snap: snap(0)});
    """
    r = run_js(code)
    check("invalid config: start returns false",
          r["ok"] is False)
    check("invalid config: onError fired, stays idle",
          r["events"] == [["error", "exercise must be between 1 and 200"]]
          and r["snap"]["phase"] == "idle" and not r["snap"]["active"])


def test_restart_after_complete():
    code = make_engine_js() + """
    e.start({initial:0, exercise:10, rest:0, reps:1}, 0);
    e.tick(10000);
    var ok = e.start({initial:0, exercise:10, rest:0, reps:2}, 20000);
    var s = snap(20000);
    JSON.stringify({ok: ok, events: events, snap: s});
    """
    r = run_js(code)
    check("restart after complete: new session starts cleanly",
          r["ok"] is True and r["snap"]["phase"] == "exercise"
          and r["snap"]["rep"] == 1 and r["snap"]["reps"] == 2
          and r["events"][-1] == ["enter", "exercise", 1, 10])


def main():
    test_validate_config()
    test_full_session_flow()
    test_no_rest_after_final_rep()
    test_zero_rest_skips_rest()
    test_zero_initial_starts_immediately()
    test_pause_resume()
    test_stop()
    test_stop_while_paused()
    test_late_tick_advances_one_phase()
    test_invalid_config_rejected()
    test_restart_after_complete()

    print("\n%d passed, %d failed" % (PASS, FAIL))
    if FAIL:
        print("Failing: %s" % ", ".join(FAILURES))
        sys.exit(1)


if __name__ == "__main__":
    main()
