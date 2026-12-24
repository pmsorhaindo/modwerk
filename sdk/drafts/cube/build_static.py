#!/usr/bin/env python3
"""Build a private, standalone 1.40C MAIN OS for ot_emu outside the checkout."""
import argparse
from functools import partial
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SDK = HERE.parents[1]


def stage(work, stock, tools):
    """The card registry aliases even omitted effects. Only discover CUBE and stock.

    USB effects can now prefer ids beyond the card's 32-entry dispatch tables.
    Keep the SDK's composition policies, without loading unrelated manifests.
    """
    sys.path.insert(0, str(SDK))
    from firmware_builder import formats

    parsed, device, _ = formats.load(stock)
    original = formats.main_image(parsed, device)
    work.mkdir(parents=True, exist_ok=False)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
    shutil.copytree(SDK / "octabam/tools", work / "tools", ignore=ignore)
    sys.path.insert(0, str(work / "tools"))
    from remix.stock_guard import OS_SHA256
    if hashlib.sha256(original).hexdigest() != OS_SHA256:
        raise ValueError("Original Octatrack OS 1.40C required")
    for policy in (SDK / "octatrack/modules").glob("*/composition.json"):
        target = work / "modules" / policy.parent.name
        target.mkdir(parents=True)
        shutil.copyfile(policy, target / policy.name)
    cube = work / "modules/cube"
    shutil.copytree(HERE, cube, ignore=ignore)
    shutil.copyfile(cube / "static_manifest.py", cube / "manifest.py")
    (work / "remixes").mkdir()
    shutil.copyfile(HERE / "static_remix.py", work / "remixes/cube.py")
    (work / "vendor").symlink_to(tools / "vendor", target_is_directory=True)
    (work / "out/raw").mkdir(parents=True)
    (work / "out/raw/section_3_MAIN_OS.bin").write_bytes(original)
    if (tools / "out/emu/ot_emu").is_file():
        (work / "out/emu").symlink_to(tools / "out/emu", target_is_directory=True)
    return original, parsed, device


def build(work, original, parsed, device):
    from firmware_builder import formats

    os.chdir(work)
    os.environ.update(REMIX="cube", BUILD="79", XBUS="1", SPEC="1", OCTABAM_STATIC_STOCK="1",
                      OCTABAM_CACHE=str(work / "out/cache"))
    sys.path[:0] = [str(work / "tools/build"), str(work / "modules/cube")]
    import ab_records as records
    import build_bus
    from remix import platform_build, runtime_build
    from static_manifest import VOICE

    if build_bus.DYNAMIC or any(k != "CUBE" and not build_bus.remix_modules()[k].is_stock
                                for k in build_bus.REMIX.modules):
        raise ValueError("Only CUBE and stock effects can use this private layout")
    image = bytearray(original)
    va, size = records.PAYLOAD_B
    start = va - records.BASE
    rows, end = records.records(image, va, size)
    org = max(a + n for space, a, n, _ in rows if space == 0 and a < 0x2000)
    words, symbols = build_bus.assemble_syms(VOICE.source_for("B", Path(VOICE.asm).read_text()), org, "CUBE")
    if org + len(words) > 0x2000:
        raise ValueError("CUBE exceeds core 1's free program memory")
    hook, = VOICE.hooks
    records.patch(image, rows, 0, hook.site_on("B"), tuple(hook.stock),
                  (0x0BF080, symbols[hook.label]), hook.note, [])
    raw = bytes(image[start:end]) + records.ot_record(0, org, words) + bytes(image[end:start + size])
    packed = runtime_build.PACKED_MAGIC + len(raw).to_bytes(4, "big") + runtime_build.pack(
        raw, platform_build.MAX_CANDIDATES)
    blob = platform_build.SIGNATURE + packed
    if max(len(raw), len(blob)) > 0x40000:
        raise ValueError("Payload B exceeds its pre-boot buffer")
    dst = 0x40B40000 + records.UNCACHED
    upload = dict(name="cube payload B", blob=blob, stage=0x40BC0000 + records.UNCACHED,
                  dst=dst, rawlen=len(raw), rhash=platform_build.roll(raw))
    # Bind the existing loader's optional upload only in this one-build process.
    platform_build.build = partial(platform_build.build, preboot=[upload])
    output = build_bus.OUT
    build_bus.OUT = output.with_name("intermediate.bin")
    try:
        build_bus.main()
        built = bytearray(build_bus.OUT.read_bytes())
    finally:
        build_bus.OUT.unlink(missing_ok=True)
        build_bus.OUT.with_suffix(".remix").unlink(missing_ok=True)
    for address, length in (records.PAYLOAD_A, records.PAYLOAD_B):
        at = address - records.BASE
        if built[at:at + length] != original[at:at + length]:
            raise ValueError("Unexpected stock DSP edits in the card remix")
    pointer = records.B_POINTER - records.BASE
    if built[pointer:pointer + 4] != va.to_bytes(4, "big"):
        raise ValueError("DSP boot no longer points at stock payload B")
    built[pointer:pointer + 4] = dst.to_bytes(4, "big")
    built[start:start + size] = image[start:start + size]
    # Check the SDK's card and SysEx round trips without emitting install media.
    main = bytes(built)
    outputs = formats.write(parsed, formats.pack_main(main, device), device, "CUBE01")
    formats.verify(outputs, parsed, main, device, "CUBE01")
    print("Verified in memory:", ", ".join(sorted(outputs)))
    output.write_bytes(main)
    digest = hashlib.sha256(built).hexdigest()
    output.with_suffix(".remix").write_text(f"cube {digest}\n")
    print(f"CUBE: {len(words)} words at B P:{org:#x}, {0x2000 - org - len(words)} free. MAIN OS sha256 {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path, help="new directory outside the checkout")
    parser.add_argument("--tools", type=Path, default=SDK / "octabam", help="Octabam root with vendor/dsp56300 and out/emu")
    args = parser.parse_args()
    work = args.work.resolve()
    if work.is_relative_to(SDK.parent):
        parser.error("keep firmware outside the repository")
    subprocess.run([sys.executable, "-B", HERE / "generate.py", "--check"], check=True)
    build(work, *stage(work, args.stock, args.tools.resolve()))
