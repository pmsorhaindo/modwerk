"""MIDI Shift Register: a runtime package for Modwerk base 0.8.8, tried over USB or Kept on the CF card.

The base owns the generator registry, the note-key event and the project-file take hooks (runtime.json).
Package ab26f21b (0.5.2, named Turing Machine then, private project detours) passed checklist steps 0-6 and
test:procedure on an MKII on base 0.8.8, 20 December 2026 (TESTING.md). This build, on the base's ev_project_*
hooks and renamed, has not run on a unit: project save/reload and a Keep need an MKII re-test.
"""
from remix.schema import Category, Detour, Gate, Kind, Linked, Module, Proof
from remix.stock_guard import stock_guard

MODULE = Module(
    name="midi-shift-register",
    key="MIDI SHIFT REGISTER",
    kind=Kind.CF_PATCH,
    doc="Live shift-register MIDI generator: a register per pattern; MODE/LOCK/LEN/SCAL/DENS/SCALE/ROOT per Part. "
        "AMP: main page; FUNC+AMP: SCALE/ROOT; encoder A push: WRITE.",
    category=Category.MIDI_USB, author="pmsorhaindo", author_url="https://github.com/pmsorhaindo",
    proof=Proof.PORT, proof_note="ColdFire port and its tests; 0.5.2 (ab26f21b) passed on an MKII, this build needs a re-test",
    linked=(
        Linked("tm", "modules/midi-shift-register/turing.s", cpu="54455", dram=True),
        Linked("tm_scale", "../machines/octatrack/modwerk_scale.s", cpu="54455", dram=True),
    ),
    detours=(
        Detour(0x4009fa2a, stock_guard(0x4009fa2a, 6, "1a818bb964bc3b78d3f8eac772a8ce85ac6df50971c59376a8e954d91d547117"),
               "tm", "tm_chord_hook",
               "MIDI note routine, a step firing, before the arpeggiator's input: a step this generator scheduled drops NOT2..NOT4, one note a step",
               kind="jmp"),
        Detour(0x4009cf4c, stock_guard(0x4009cf4c, 8, "dc335d0aed0cc4febec4501776825159505f5b413de340f6e74208856577c47b"),
               "tm", "tm_eval_hook",
               "MIDI per-step trig evaluator entry: on a track whose MODE is ON in the pattern every step is a note trig (or a rest, DENS) from the register, with the step's own locks (stock evaluates them and the condition); swing kept, no microtiming",
               kind="jmp", pad_to=8),
        Detour(0x4009c076, stock_guard(0x4009c076, 6, "76a4f6d1f0d5e7cd6237305e04fe6217524882ec299e152ebbc427bea2661e8e"),
               "tm", "tm_play_hook",
               "PLAY, before the first step is copied: a track whose MODE is ON in the first step's pattern gets the register's step (the register advances at PLAY)",
               kind="jmp"),
        Detour(0x40085404, stock_guard(0x40085404, 10, "b678e29e402f630cea4aed162fe7ec87d558348e8f2bf305f199263e67cf1bec"), "tm", "tm_project_loaded_hook",
               "the engine's project load done, before the base's seam at 0x4008540e: a storing load holds every track OFF until here (no base hook reports it)", pad_to=10),
        Detour(0x4004ecfc, stock_guard(0x4004ecfc, 8, "4c0570fc6ef0682508e64de2367e111c27f895b6b78e58c300b3f2e7b8010118"),
               "tm", "tm_push_hook",
               "encoder-push handler entry: knob A pushed and released on the SHIFTREG page with MODE ON writes the sequence into the track's trigs (WRITE, popup MIDI TRACK WRITTEN); stock goes on",
               kind="jmp", pad_to=8),
        Detour(0x4009fb58, stock_guard(0x4009fb58, 6, "b9fd3e826833844716d1d4904ee373c65d291047e78b9f34f8d9e3c95dac30fd"),
               "tm", "tm_note_key_entry", "the local scale snap after TRAN"),
    ),
    gates=(Gate("modules/midi-shift-register/verify.py", remix_arg=False, venv=True),),
)
