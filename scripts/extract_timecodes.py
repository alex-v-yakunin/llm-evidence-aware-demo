"""
Extract per-paragraph timecodes from an ElevenLabs AAF project file.

ElevenLabs distributes narration clips across two parallel stereo tracks
(slots 1 and 2) in a CompositionMob, with Filler (silence) gaps ensuring
only one track plays at any given time.  Sorting all SourceClip positions
by their timeline offset gives the correct playback order.

Usage:
    python3 scripts/extract_timecodes.py \
        docs/ElevenLabs_Untitled_project.aaf \
        frontend/src/data/tourTimecodes.ts
"""

import sys
from fractions import Fraction

try:
    import aaf2
except ImportError:
    print("Install with: pip install --user pyaaf2", file=sys.stderr)
    sys.exit(1)

AAF_PATH = sys.argv[1] if len(sys.argv) > 1 else "docs/ElevenLabs_Untitled_project.aaf"
OUT_PATH  = sys.argv[2] if len(sys.argv) > 2 else "frontend/src/data/tourTimecodes.ts"


def collect_clip_starts(aaf_path: str) -> list[float]:
    clips: list[tuple[float, float]] = []  # (start_sec, dur_sec)

    with aaf2.open(aaf_path, "r") as f:
        for mob in f.content.mobs:
            if type(mob).__name__ != "CompositionMob":
                continue
            for slot in mob.slots:
                edit_rate = Fraction(slot["EditRate"].value)
                seg = slot.segment
                if type(seg).__name__ != "Sequence":
                    continue
                pos = 0  # accumulated samples within this slot
                for comp in seg.components:
                    length = int(comp["Length"].value)
                    if type(comp).__name__ == "SourceClip":
                        start_sec = float(Fraction(pos) / edit_rate)
                        dur_sec   = float(Fraction(length) / edit_rate)
                        clips.append((start_sec, dur_sec))
                    pos += length

    clips.sort(key=lambda x: x[0])
    return [start for start, _dur in clips]


def write_ts(starts: list[float], out_path: str) -> None:
    formatted = ", ".join(f"{s:.3f}" for s in starts)
    ts = f"""// Timecodes in seconds for each of the {len(starts)} tour steps.
// Generated from docs/ElevenLabs_Untitled_project.aaf by scripts/extract_timecodes.py
// Re-run the script to refresh after re-generating the narration audio.
export const STEP_TIMECODES: number[] = [{formatted}];
"""
    with open(out_path, "w") as fh:
        fh.write(ts)
    print(f"Written {len(starts)} timecodes → {out_path}")


if __name__ == "__main__":
    starts = collect_clip_starts(AAF_PATH)
    print(f"Found {len(starts)} clips:")
    for i, s in enumerate(starts):
        m = int(s) // 60
        sec = s - m * 60
        print(f"  Step {i:2d}: {m}:{sec:05.2f}  ({s:.3f}s)")
    write_ts(starts, OUT_PATH)
