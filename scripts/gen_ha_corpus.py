#!/usr/bin/env python3
"""scripts/gen_ha_corpus.py — generate a home-automation training corpus.

Produces a plain UTF-8 text file of <trigger>:<canonical> pairs for training
the Atome LM on ESP32-WROOM-32 (ATOME_MAX_SEQ=24).

Design constraint: every pair (trigger + ':' + canonical) must be ≤ 22 bytes
so that at inference time the user types the trigger + ':' and the model has
enough remaining budget within seq=24 to emit the canonical response.

Usage:
    python scripts/gen_ha_corpus.py --output data/home_automation.txt
    python scripts/gen_ha_corpus.py --output data/home_automation.txt --repeats 600
"""
from __future__ import annotations

import argparse
import random
from pathlib import Path

# ---------------------------------------------------------------------------
# Vocabulary tables
# ---------------------------------------------------------------------------

# room abbreviation → short room tag used in canonical output
ROOMS = {
    "wz":  "wz",   # Wohnzimmer
    "ku":  "ku",   # Küche (ASCII: ku)
    "sz":  "sz",   # Schlafzimmer
    "bad": "bad",  # Badezimmer
    "fl":  "fl",   # Flur
}

# device → canonical device letter
LIGHT_CMD  = "l"
FAN_CMD    = "f"
HEAT_CMD   = "h"
DOOR_CMD   = "d"
BLIND_CMD  = "b"
ALARM_CMD  = "a"
PLUG_CMD   = "p"   # Steckdose

# ---------------------------------------------------------------------------
# Pair definitions: (trigger, canonical)
# All entries must satisfy: len(trigger) + 1 + len(canonical) <= 22
# ---------------------------------------------------------------------------

def build_pairs() -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []

    # -- Lights per room -------------------------------------------------
    for abbr, tag in ROOMS.items():
        # e.g. "wz licht an:l_wz=1"
        on_trigger  = f"{abbr} licht an"
        off_trigger = f"{abbr} licht aus"
        on_canon    = f"{LIGHT_CMD}_{tag}=1"
        off_canon   = f"{LIGHT_CMD}_{tag}=0"
        _add(pairs, on_trigger,  on_canon)
        _add(pairs, off_trigger, off_canon)

    # -- Lights all rooms ------------------------------------------------
    _add(pairs, "gz licht an",  "l_gz=1")
    _add(pairs, "gz licht aus", "l_gz=0")

    # -- Fan on/off ------------------------------------------------------
    _add(pairs, "fan an",     f"{FAN_CMD}=1")
    _add(pairs, "fan aus",    f"{FAN_CMD}=0")
    _add(pairs, "fan hoch",   f"{FAN_CMD}=+")
    _add(pairs, "fan runter", f"{FAN_CMD}=-")

    # -- Heating setpoints (15–28 °C) and off ----------------------------
    _add(pairs, "heiz aus", f"{HEAT_CMD}=0")
    for temp in range(15, 29):
        trigger = f"heiz {temp}"
        canon   = f"{HEAT_CMD}={temp}"
        _add(pairs, trigger, canon)

    # -- Blinds per room (hoch / runter) — use "bl" trigger to stay ≤22 bytes
    for abbr, tag in ROOMS.items():
        _add(pairs, f"bl {abbr} hoch",   f"{BLIND_CMD}_{tag}=u")
        _add(pairs, f"bl {abbr} runter", f"{BLIND_CMD}_{tag}=d")

    # -- Door open/close --------------------------------------------------
    _add(pairs, "tue auf", f"{DOOR_CMD}=1")
    _add(pairs, "tue zu",  f"{DOOR_CMD}=0")

    # -- Alarm on/off -----------------------------------------------------
    _add(pairs, "alarm an",  f"{ALARM_CMD}=1")
    _add(pairs, "alarm aus", f"{ALARM_CMD}=0")

    # -- Smart plug per room ---------------------------------------------
    for abbr, tag in ROOMS.items():
        _add(pairs, f"steck {abbr} an",  f"{PLUG_CMD}_{tag}=1")
        _add(pairs, f"steck {abbr} aus", f"{PLUG_CMD}_{tag}=0")

    return pairs


def _add(pairs: list, trigger: str, canon: str) -> None:
    full = f"{trigger}:{canon}"
    if len(full.encode()) > 22:
        raise ValueError(f"pair too long ({len(full.encode())} bytes): {full!r}")
    pairs.append((trigger, canon))


# ---------------------------------------------------------------------------
# Corpus generation
# ---------------------------------------------------------------------------

def generate(pairs: list[tuple[str, str]], repeats: int, shuffle: bool) -> str:
    lines: list[str] = []
    for trigger, canon in pairs:
        for _ in range(repeats):
            lines.append(f"{trigger}:{canon}")

    if shuffle:
        random.shuffle(lines)

    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output",  type=Path, default=Path("data/home_automation.txt"))
    ap.add_argument("--repeats", type=int,  default=400,
                    help="times each pair is repeated in the corpus (default: 400)")
    ap.add_argument("--shuffle", action="store_true",
                    help="shuffle lines so pairs are interleaved during training")
    ap.add_argument("--seed",    type=int,  default=42)
    args = ap.parse_args()

    random.seed(args.seed)
    pairs = build_pairs()

    print(f"vocabulary: {len(pairs)} distinct pairs")
    for t, c in pairs:
        full = f"{t}:{c}"
        print(f"  {full!r:30s}  ({len(full.encode())} bytes)")

    corpus = generate(pairs, args.repeats, args.shuffle)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(corpus, encoding="utf-8")

    lines = corpus.count("\n")
    size  = len(corpus.encode())
    print(f"\nwrote {args.output}: {lines:,} lines, {size:,} bytes ({size/1024:.1f} KB)")
    print(f"training hint: --seq-len 32 --steps 3000")


if __name__ == "__main__":
    main()
