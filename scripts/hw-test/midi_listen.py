#!/usr/bin/env python3
"""Read-only passive USB-MIDI listener for Octatrack hardware tests.
Never opens an output port or sends MIDI/SysEx bytes."""

import argparse
import json
import sys
import time
import mido


def main():
    p = argparse.ArgumentParser(description="Passively record MIDI notes from an input port.")
    p.add_argument("--port", default="Elektron Octatrack DPS-1")
    p.add_argument("--channel", type=int, default=None, help="1-based MIDI channel filter")
    p.add_argument("--seconds", type=float, default=2.0)
    p.add_argument("--out", default=None)
    args = p.parse_args()

    msgs = []
    open_notes = {}
    deadline = time.time() + args.seconds
    with mido.open_input(args.port) as port:
        for _ in port.iter_pending():
            pass
        while time.time() < deadline:
            for msg in port.iter_pending():
                if msg.type not in ("note_on", "note_off"):
                    continue
                ch = msg.channel + 1
                if args.channel is not None and ch != args.channel:
                    continue
                msgs.append({"t": round(time.time(), 4), "type": msg.type, "ch": ch, "note": msg.note, "vel": msg.velocity})
                k = (ch, msg.note)
                if msg.type == "note_on" and msg.velocity > 0:
                    open_notes[k] = open_notes.get(k, 0) + 1
                else:
                    open_notes[k] = max(0, open_notes.get(k, 0) - 1)
            time.sleep(0.003)

    note_ons = [m["note"] for m in msgs if m["type"] == "note_on" and m["vel"] > 0]
    note_offs = [m["note"] for m in msgs if m["type"] == "note_off" or (m["type"] == "note_on" and m["vel"] == 0)]
    summary = {
        "port": args.port,
        "channel_filter": args.channel,
        "note_on_count": len(note_ons),
        "note_off_count": len(note_offs),
        "hanging_notes": [list(k) for k, v in open_notes.items() if v > 0],
        "note_ons": note_ons,
    }
    text = json.dumps(summary, indent=2)
    if args.out:
        with open(args.out, "w") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    sys.exit(main())

