#!/usr/bin/env python3
"""Lightweight QML sanity check (no Qt available in this environment).

Checks every .qml file for:
  - balanced (), [], {} outside strings and comments
  - no tabs
  - import blocks present

This is NOT a QML parser; it catches gross syntax accidents only.
Run from the repo root:  python3 tools/check_qml.py
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def strip_strings_and_comments(line, in_block_comment):
    """Remove // comments, /* */ blocks and string contents from a line."""
    out = []
    i = 0
    in_string = None
    while i < len(line):
        c = line[i]
        if in_block_comment:
            if c == "*" and i + 1 < len(line) and line[i + 1] == "/":
                in_block_comment = False
                i += 2
                continue
            i += 1
            continue
        if in_string:
            if c == "\\":
                i += 2
                continue
            if c == in_string:
                in_string = None
            i += 1
            continue
        if c == "/" and i + 1 < len(line):
            if line[i + 1] == "/":
                break
            if line[i + 1] == "*":
                in_block_comment = True
                i += 2
                continue
        if c in "\"'":
            in_string = c
            i += 1
            continue
        out.append(c)
        i += 1
    return "".join(out), in_block_comment


def check_file(path):
    errors = []
    stack = []
    pairs = {")": "(", "]": "[", "}": "{"}
    in_block_comment = False
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    has_import = any(l.strip().startswith("import ") for l in lines)
    if not has_import:
        errors.append("no import statement found")

    for lineno, line in enumerate(lines, 1):
        if "\t" in line:
            errors.append("line %d: tab character" % lineno)
        code, in_block_comment = strip_strings_and_comments(line, in_block_comment)
        for c in code:
            if c in "([{":
                stack.append((c, lineno))
            elif c in ")]}":
                if not stack or stack[-1][0] != pairs[c]:
                    errors.append("line %d: unbalanced '%s'" % (lineno, c))
                else:
                    stack.pop()
    for c, lineno in stack:
        errors.append("line %d: unclosed '%s'" % (lineno, c))
    return errors


def main():
    qml_files = []
    for dirpath, _dirnames, filenames in os.walk(os.path.join(ROOT, "qml")):
        for fn in filenames:
            if fn.endswith(".qml"):
                qml_files.append(os.path.join(dirpath, fn))
    qml_files.sort()

    failed = False
    for path in qml_files:
        errors = check_file(path)
        rel = os.path.relpath(path, ROOT)
        if errors:
            failed = True
            print("FAIL %s" % rel)
            for e in errors:
                print("       %s" % e)
        else:
            print("OK   %s" % rel)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
