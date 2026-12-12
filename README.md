# Universe Hopper

An extensible autonomous-character simulation. A character with needs, mood,
memory, and beliefs lives in one world at a time, acts on a loop, journals
what happens, and jumps to the next universe when a world arc completes.
Built 2026-12-12 at Jodie's word, inspired by Pino the autonomous AI bird.

## How it works

- `engine.py` — the loop: Sense → Feel → Decide → Act → Journal → Sleep.
  Needs/mood are plain code. Decisions come from weighted drives + world
  events; the journal and beliefs are written every tick.
- `worlds/*.json` — one file per universe. **Add a world by dropping in a
  new JSON file** (copy any existing one) and adding its slug to
  `state/state.json` → `world_queue`, or just leave it in the folder and
  the engine will offer it after the queue runs out.
- `characters/*.json` — one file per character. Add characters the same way.
- `state/state.json` — the living save: current world, day, needs, mood,
  memories, beliefs, skills, relationships, inventory.
- `logs/journal.md` — the character's journal, appended every tick.

## Run it

```sh
python3 ~/workspace/universe-hopper/engine.py tick     # one tick (a few hours in-world)
python3 ~/workspace/universe-hopper/engine.py day      # a full in-world day (4 ticks)
python3 ~/workspace/universe-hopper/engine.py status   # print current state
python3 ~/workspace/universe-hopper/engine.py jump     # force-jump to next world
```

## Adding a world

Copy `worlds/dragon-ball.json`, change the fields:

- `name`, `slug`, `genre`, `power_system`
- `locations` — places the character can visit
- `people` — NPCs they can meet (name + trait)
- `events` — things that can happen (text, drive it feeds, mood effect)
- `arc_goal` — what completes this world and triggers the jump
- `arc_length_days` — how long the arc runs

## Adding a character

Copy `characters/jafear.json`: name, traits, drives, starting skills.
Set `active_character` in `state/state.json` to switch.

## World queue (Jodie's order, 2026-12-11/12)

Dragon Ball → Naruto → Bleach → keep jumping:
No Man's Sky, Jump Force, GTA 6, Xenoverse 2, Once Human, Minecraft, Anthem.
