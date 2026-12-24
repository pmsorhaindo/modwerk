"""Source draft. Only build_static.py installs the private 1.40C detours.

There is no USB adapter yet. In particular, never offer the fixed sixth row
or the pre-boot upload in static_manifest.py as composable base hooks.
"""
from remix.schema import Category, Gate, Kind, Module, Proof

MODULE = Module(
    name="cube", key="CUBE", kind=Kind.HYBRID, category=Category.MACHINES,
    author="pmsorhaindo", author_url="https://github.com/pmsorhaindo",
    doc="CUBE wavetable source for T1–T4. Standalone static-stock emulator build only.",
    proof=Proof.PORT, proof_note="Private image only. MKII and USB lifecycle untested.",
    gates=(Gate("modules/cube/verify.py", remix_arg=False),),
)
