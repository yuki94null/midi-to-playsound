from pathlib import Path
from collections import defaultdict
import mido
from mido import tick2second

# =========================
# Settings
# =========================

PROJECT_DIR = Path(__file__).resolve().parent.parent
MIDI_FILE = PROJECT_DIR / "input.mid"

SOUND_ID = "minecraft:block.note_block.flute"
SOUND_SOURCE = "music"
TARGET = "@a"

TPS = 20

# =========================
# Pitch conversion
# =========================

def note_to_pitch(note: int) -> float:
    return 2 ** ((note - 60) / 12)


# =========================
# Main
# =========================

output_dir = PROJECT_DIR / "output"
output_dir.mkdir(exist_ok=True)

mid = mido.MidiFile(MIDI_FILE)

tempo = 500000  # BPM 120 default
events = []

active_notes = {}
last_note_end_tick = 0

for track in mid.tracks:
    abs_tick = 0

    for msg in track:
        abs_tick += msg.time

        if msg.type == "set_tempo":
            tempo = msg.tempo

        elif msg.type == "note_on" and msg.velocity > 0:
            active_notes[(msg.channel, msg.note)] = abs_tick

            seconds = tick2second(
                abs_tick,
                mid.ticks_per_beat,
                tempo
            )

            mc_tick = round(seconds * TPS)

            pitch = note_to_pitch(msg.note)

            events.append((mc_tick, pitch))

        elif msg.type == "note_off" or (
            msg.type == "note_on" and msg.velocity == 0
        ):
            key = (msg.channel, msg.note)

            if key in active_notes:
                end_seconds = tick2second(
                    abs_tick,
                    mid.ticks_per_beat,
                    tempo
                )

                end_mc_tick = round(end_seconds * TPS)

                last_note_end_tick = max(
                    last_note_end_tick,
                    end_mc_tick
                )

                del active_notes[key]

# =========================
# Group by Minecraft tick
# =========================

grouped = defaultdict(list)

for mc_tick, pitch in events:
    grouped[mc_tick].append(pitch)

# =========================
# Write mcfunction files
# =========================

for mc_tick, pitches in grouped.items():
    file_path = output_dir / f"{mc_tick}.mcfunction"

    with open(file_path, "w", encoding="utf-8") as f:
        for pitch in pitches:
            f.write(
                f"playsound {SOUND_ID} {SOUND_SOURCE} {TARGET} ~ ~ ~ 1.0 {pitch:.6f} 0.0\n"
            )

# =========================
# Summary
# =========================

if grouped:
    last_start_tick = max(grouped.keys())

    print(f"Generated {len(grouped)} mcfunction files in '{output_dir}'")
    print(f"Last note start tick : {last_start_tick}")
    print(f"Last note end tick   : {last_note_end_tick}")
    print(f"Silent after tick    : {last_note_end_tick + 1}")
else:
    print("No note events found.")