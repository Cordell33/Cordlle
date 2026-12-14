"""Prepare the approved December CORDLLE puzzle without releasing it before midnight."""

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import time

# December 15, 2026 at 12:00 a.m. America/New_York = 05:00 UTC (EST).
RELEASE_AT = datetime(2026, 12, 15, 5, tzinfo=timezone.utc)
RELEASE_END = RELEASE_AT + timedelta(days=1)

QUESTIONS = [
    "Four dots in Morse code, or U+0048 in Unicode",
    "A humorous 1839 misspelling of 'all correct' gave rise to this now-common abbreviation",
    "A deep, bowl-shaped cooking pan commonly used in Chinese cuisine",
    "The double-___ experiment demonstrates wave-particle duality, including with electrons",
    "The 2 on a playing card, or a 40-40 score in tennis",
    "The river that inspired the name of Jeff Bezos's company",
    "Toward the front; ahead in time or progress; or to send something onward",
    "An intensive, fast-paced training program designed to build specific skills or discipline",
    "",
]

ANSWERS = [list(answer) for answer in [
    "H", "OK", "WOK", "SLIT", "DEUCE", "AMAZON", "FORWARD", "BOOTCAMP", "REPLENISH"
]]

EXPECTED_CURRENT_QUESTIONS = [
    "A toy store whose mascot is a giraffe famously depicted this letter backward in its name",
    "One of the two states a light or switch can be in",
    "The other state a light, switch, or device can be in",
    "A skilled, professionally trained cook",
    "Modeled on Florida, this long-anticipated video game is scheduled to release 13 years after its predecessor",
    "A gender-neutral term for a person you're married to",
    "This portable, battery-powered music player, popular in the '80s, is often associated with hip-hop culture",
    "Cash, greeting cards, and especially letters are often placed inside this stationery item",
    "",
]

EXPECTED_CURRENT_ANSWERS = [list(answer) for answer in [
    "R", "ON", "OFF", "CHEF", "GTAVI", "SPOUSE", "BOOMBOX", "ENVELOPE", "CHRISTMAS"
]]


def replacement(name, rows):
    lines = []
    for index, row in enumerate(rows):
        suffix = "," if index < len(rows) - 1 else ""
        if index == len(rows) - 1:
            suffix += (" // final row has no visible question text" if name == "questions"
                       else " // final CORDLLE word")
        lines.append("      " + json.dumps(row, ensure_ascii=False) + suffix)
    return "    const " + name + " = [\n" + "\n".join(lines) + "\n    ];"


def prepare(document):
    if len(QUESTIONS) != 9 or QUESTIONS[-1] != "":
        raise ValueError("Expected eight clues and an empty final clue")
    if [len(row) for row in ANSWERS] != list(range(1, 10)):
        raise ValueError("Answers must fit the nine CORDLLE rows")

    expected_rows = {
        "questions": EXPECTED_CURRENT_QUESTIONS,
        "correctAnswers": EXPECTED_CURRENT_ANSWERS,
    }
    new_rows = {
        "questions": QUESTIONS,
        "correctAnswers": ANSWERS,
    }

    for name in ("questions", "correctAnswers"):
        pattern = re.compile(r"^    const " + name + r" = \[.*?^    \];", re.M | re.S)
        matches = list(pattern.finditer(document))
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one {name} declaration")

        previous = matches[0].group(0)
        expected = replacement(name, expected_rows[name])
        updated = replacement(name, new_rows[name])

        # Idempotent if already released; otherwise refuse to overwrite
        # any unexpected puzzle edits made after this release was prepared.
        if previous != updated and previous != expected:
            raise ValueError(f"{name} changed since preparation; refusing to overwrite it")

        document = pattern.sub(lambda _: updated, document, count=1)

    return document


def is_release_window(now):
    return RELEASE_AT <= now < RELEASE_END


def wait_until_release():
    now = datetime.now(timezone.utc)

    # Scheduled pre-release runs may begin up to 30 minutes early.
    if now < RELEASE_AT - timedelta(minutes=30) or now >= RELEASE_END:
        print("due=false")
        return

    while now < RELEASE_AT:
        time.sleep(min(30, (RELEASE_AT - now).total_seconds()))
        now = datetime.now(timezone.utc)

    print("due=" + str(is_release_window(now)).lower())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["check", "apply", "wait"])
    parser.add_argument("--file", type=Path, default=Path("index.html"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if args.operation == "wait":
        wait_until_release()
        return

    updated = prepare(args.file.read_text())

    if args.operation == "apply":
        if not is_release_window(datetime.now(timezone.utc)):
            raise SystemExit("Release is restricted to December 15, 2026, Eastern time")
        args.file.write_text(updated)
        print("December REPLENISH puzzle applied")
    else:
        if args.output:
            args.output.write_text(updated)
        print("Approved December puzzle validated; live index.html unchanged")


if __name__ == "__main__":
    main()
