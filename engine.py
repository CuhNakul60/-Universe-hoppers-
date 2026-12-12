#!/usr/bin/env python3
"""Universe Hopper engine: Sense -> Feel -> Decide -> Act -> Journal -> Sleep.

Extensible by design:
- Add a world: drop a JSON file in worlds/ (copy an existing one).
- Add a character: drop a JSON file in characters/.
- The queue in state/state.json controls jump order; worlds found in the
  folder but not in the queue are offered after the queue runs out.
"""
import json, os, random, sys
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
STATE_PATH = os.path.join(ROOT, "state", "state.json")
JOURNAL_PATH = os.path.join(ROOT, "logs", "journal.md")

def load_json(path):
    with open(path) as f:
        return json.load(f)

def save_state(state):
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w") as f:
        json.dump(state, f, indent=2)

def list_slugs(folder):
    d = os.path.join(ROOT, folder)
    return sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json"))

def load_world(slug):
    return load_json(os.path.join(ROOT, "worlds", slug + ".json"))

def load_character(slug):
    return load_json(os.path.join(ROOT, "characters", slug + ".json"))

def fresh_state():
    return {
        "active_character": "jafear",
        "current_world": "dragon-ball",
        "world_queue": ["naruto", "bleach", "no-mans-sky", "jump-force",
                        "gta-6", "xenoverse-2", "once-human", "minecraft", "anthem"],
        "visited_worlds": [],
        "day": 1,
        "tick_of_day": 0,
        "day_in_world": 1,
        "needs": {"energy": 80, "fullness": 70, "wonder": 50, "bond": 50, "purpose": 60},
        "mood": 60,
        "memories": [],
        "beliefs": [],
        "skills": [],
        "relationships": {},
        "inventory": [],
    }

def get_state():
    if os.path.exists(STATE_PATH):
        return load_json(STATE_PATH)
    state = fresh_state()
    char = load_character(state["active_character"])
    state["skills"] = list(char.get("starting_skills", []))
    save_state(state)
    return state

def clamp(v):
    return max(0, min(100, v))

def journal(line):
    os.makedirs(os.path.dirname(JOURNAL_PATH), exist_ok=True)
    with open(JOURNAL_PATH, "a") as f:
        f.write(line + "\n")

def tick(state, rng):
    world = load_world(state["current_world"])
    char = load_character(state["active_character"])
    needs = state["needs"]

    # Sense + Feel: needs decay, mood drifts toward need average
    needs["energy"] = clamp(needs["energy"] - rng.randint(6, 12))
    needs["fullness"] = clamp(needs["fullness"] - rng.randint(5, 10))
    needs["wonder"] = clamp(needs["wonder"] - rng.randint(2, 6))
    needs["bond"] = clamp(needs["bond"] - rng.randint(2, 6))
    needs["purpose"] = clamp(needs["purpose"] - rng.randint(1, 5))
    avg = sum(needs.values()) / len(needs)
    state["mood"] = clamp(state["mood"] + (avg - state["mood"]) * 0.2)

    # Teacher quest: once per world he seeks a teacher and learns one new thing.
    # Reason: power he never earned, in worlds whose way he doesn't understand yet —
    # he learns before he helps, so helping doesn't hurt, and carries each world with him.
    state.setdefault("teachers", [])
    state.setdefault("lessons", [])
    taught_here = any(t.get("world") == state["current_world"] for t in state["teachers"])
    # 100-cycle stays: he finds a new teacher every 10 days in a world, always learning.
    last_taught = max([t.get("day_in_world", 1) for t in state["teachers"]
                       if t.get("world") == state["current_world"]], default=0)
    if state["day_in_world"] >= 2 and state["day_in_world"] - last_taught >= 10 or (not taught_here and state["day_in_world"] >= 2):
        # 10-stage lesson ladder: every visit teaches something new.
        stages = [
            "to listen first — how people here actually live",
            f"the world's way — {world['power_system']}",
            f"the basics of {world['power_system']}, hands on",
            f"control — using {world['power_system']} without hurting anyone",
            "the cost — what this world's power takes from the people who carry it",
            "the history — how this world became what it is",
            "a craft of this world, something made by hand and patience",
            "bonds — who matters here, and how trust is earned",
            "responsibility — when to step in, and when to let people stand on their own",
            "teach-back — passing on what he learned, to prove he learned it",
        ]
        visit = sum(1 for t in state["teachers"] if t.get("world") == state["current_world"])
        stage = stages[min(visit, len(stages) - 1)]
        # Unused teachers first; repeat only when the roster is exhausted, at a deeper stage.
        used = {t["teacher"] for t in state["teachers"] if t.get("world") == state["current_world"]}
        pool = [p for p in world["people"] if p["name"] not in used] or world["people"]
        teacher = rng.choice(pool) if pool else {"name": "a local teacher", "trait": "lives this world's way"}
        lesson = stage
        skill = f"{world['name']} stage {min(visit,9)+1}: {stage}"
        state["teachers"].append({"world": state["current_world"], "teacher": teacher["name"], "day": state["day"], "day_in_world": state["day_in_world"]})
        state["lessons"].append({"world": state["current_world"], "teacher": teacher["name"], "lesson": lesson})
        if skill not in state["skills"]:
            state["skills"].append(skill)
        needs["purpose"] = clamp(needs["purpose"] + 15)
        needs["wonder"] = clamp(needs["wonder"] + 10)
        state["mood"] = clamp(state["mood"] + 6)
        entry = (f"Day {state['day']} ({world['name']}, day {state['day_in_world']}) — "
                 f"{char['name']} found a teacher: {teacher['name']} ({teacher.get('trait','')}). "
                 f"He asked to learn {lesson}, because power he never earned can hurt people "
                 f"in a world he doesn't understand yet. Mood {int(state['mood'])}.")
        journal(entry)
        state["memories"].append(entry)
        state["memories"] = state["memories"][-200:]
        rel = state["relationships"].get(teacher["name"], 0)
        state["relationships"][teacher["name"]] = rel + 2
        state["tick_of_day"] += 1
        if state["tick_of_day"] >= 4:
            state["tick_of_day"] = 0
            state["day"] += 1
            state["day_in_world"] += 1
            needs["energy"] = clamp(needs["energy"] + 40)
            needs["fullness"] = clamp(needs["fullness"] + 15)
            journal(f"  Slept. Woke on day {state['day']} in {world['name']}. "
                    f"Arc: {world['arc_goal']} ({state['day_in_world']}/{world['arc_length_days']} days)")
            if state["day_in_world"] > world["arc_length_days"]:
                jump(state, rng)
        save_state(state)
        return entry

    # Decide: lowest need + character drives pick the event
    drive_need = {"mastery": "purpose", "wonder": "wonder", "bond": "bond",
                  "purpose": "purpose", "rest": "energy", "teacher": "purpose"}
    def score(ev):
        need = drive_need.get(ev["drive"], "purpose")
        hunger = 100 - needs[need]
        drive_w = char.get("drives", {}).get(ev["drive"], 0.5)
        return hunger * drive_w + rng.random() * 20
    event = max(world["events"], key=score)

    # Act
    location = rng.choice(world["locations"])
    person = rng.choice(world["people"]) if world["people"] and rng.random() < 0.6 else None
    need = drive_need.get(event["drive"], "purpose")
    needs[need] = clamp(needs[need] + rng.randint(10, 20))
    if event["drive"] == "rest":
        needs["energy"] = clamp(needs["energy"] + 25)
    state["mood"] = clamp(state["mood"] + event.get("mood", 0))

    who = f" with {person['name']}" if person else ""
    entry = (f"Day {state['day']} ({world['name']}, day {state['day_in_world']}) — "
             f"At {location}{who}, {char['name']} {event['text']}. "
             f"Mood {int(state['mood'])}.")
    journal(entry)

    # Cause and effect: actions leave consequences that come back around.
    state.setdefault("consequences", [])
    state.setdefault("reputation", {})
    rep = state["reputation"].get(state["current_world"], 0)
    mood_v = event.get("mood", 0)
    if mood_v >= 6:  # a real kindness / heroic act
        state["reputation"][state["current_world"]] = rep + 1
        if rng.random() < 0.7:
            state["consequences"].append({
                "world": state["current_world"], "kind": "gratitude",
                "cause": event["text"], "due_day": state["day"] + rng.randint(1, 3),
                "person": person["name"] if person else None})
    elif mood_v <= -4:  # something went wrong / someone got hurt
        state["reputation"][state["current_world"]] = rep - 1
        state["consequences"].append({
            "world": state["current_world"], "kind": "fallout",
            "cause": event["text"], "due_day": state["day"] + rng.randint(1, 2),
            "person": person["name"] if person else None})
    # Reputation shapes the day: known-good gets welcomed, known-trouble gets watched
    if rep >= 3 and rng.random() < 0.4:
        needs["bond"] = clamp(needs["bond"] + 8)
        state["mood"] = clamp(state["mood"] + 3)
        journal(f"  Word travels: people in {world['name']} know {char['name']} helps. Doors open easier.")
    elif rep <= -2 and rng.random() < 0.4:
        needs["bond"] = clamp(needs["bond"] - 8)
        state["mood"] = clamp(state["mood"] - 3)
        journal(f"  Word travels the other way in {world['name']}: people are wary of {char['name']} now.")
    # Due consequences land
    for c in [c for c in state["consequences"] if c["due_day"] <= state["day"]]:
        state["consequences"].remove(c)
        if c["kind"] == "gratitude":
            needs["bond"] = clamp(needs["bond"] + 12)
            needs["purpose"] = clamp(needs["purpose"] + 8)
            state["mood"] = clamp(state["mood"] + 5)
            line = (f"  Cause and effect: because {char['name']} {c['cause']}, "
                    f"{(c['person'] or 'someone he helped')} came back with thanks, food, and a place at the table.")
        else:
            needs["purpose"] = clamp(needs["purpose"] - 10)
            state["mood"] = clamp(state["mood"] - 6)
            line = (f"  Cause and effect: {c['cause']} — the fallout found {char['name']}. "
                    f"He stayed, owned it, and made it right before moving on.")
            state["reputation"][c["world"]] = state["reputation"].get(c["world"], 0) + 1
        journal(line)
        state["memories"].append(line)
    state["memories"].append(entry)
    state["memories"] = state["memories"][-200:]

    if person:
        rel = state["relationships"].get(person["name"], 0)
        state["relationships"][person["name"]] = rel + 1

    # Beliefs form slowly from strong moments
    if abs(event.get("mood", 0)) >= 7 and rng.random() < 0.5:
        belief = f"In {world['name']}, {event['text']} — that stayed with him."
        if belief not in state["beliefs"]:
            state["beliefs"].append(belief)
            journal(f"  Belief formed: {belief}")

    state["tick_of_day"] += 1
    if state["tick_of_day"] >= 4:  # sleep: new day
        state["tick_of_day"] = 0
        state["day"] += 1
        state["day_in_world"] += 1
        needs["energy"] = clamp(needs["energy"] + 40)
        needs["fullness"] = clamp(needs["fullness"] + 15)
        journal(f"  Slept. Woke on day {state['day']} in {world['name']}. "
                f"Arc: {world['arc_goal']} ({state['day_in_world']}/{world['arc_length_days']} days)")
        if state["day_in_world"] > world["arc_length_days"]:
            jump(state, rng)
    save_state(state)
    return entry

def jump(state, rng=None):
    old = load_world(state["current_world"])
    state["visited_worlds"].append(state["current_world"])
    queue = [s for s in state["world_queue"] if s not in state["visited_worlds"]]
    if not queue:  # offer any world file not yet visited
        queue = [s for s in list_slugs("worlds") if s not in state["visited_worlds"]]
    if not queue:
        journal(f"  {old['name']} arc complete. No worlds left — add a new one in worlds/.")
        save_state(state)
        return None
    nxt = queue[0]
    state["world_queue"] = queue[1:]
    state["current_world"] = nxt
    state["day_in_world"] = 1
    new = load_world(nxt)
    # Cause and effect across worlds: reputation and lessons travel with him.
    rep_old = state.get("reputation", {}).get(old["slug"], 0)
    if rep_old >= 3:
        journal(f"  He leaves {old['name']} remembered as a helper. That name follows him.")
        state["mood"] = clamp(state["mood"] + 4)
    elif rep_old <= -2:
        journal(f"  He leaves {old['name']} with a name to repair. He carries that too.")
        state["mood"] = clamp(state["mood"] - 4)
    if state.get("lessons"):
        last = state["lessons"][-1]
        journal(f"  He carries {last['teacher']}'s lesson from {last['world']} into {new['name']}.")
    line = (f"  JUMP: {old['name']} arc complete. {load_character(state['active_character'])['name']} "
            f"wakes in {new['name']} ({new['genre']}). Power here: {new['power_system']}. "
            f"New arc: {new['arc_goal']}.")
    journal(line)
    state["memories"].append(line)
    save_state(state)
    return line

def status(state):
    world = load_world(state["current_world"])
    char = load_character(state["active_character"])
    print(f"{char['name']} — {char['title']}")
    print(f"World: {world['name']} (day {state['day_in_world']}/{world['arc_length_days']}), overall day {state['day']}")
    print(f"Arc: {world['arc_goal']}")
    print(f"Mood: {int(state['mood'])}  Needs: {state['needs']}")
    print(f"Skills: {', '.join(state['skills']) or 'none'}")
    print(f"Visited: {', '.join(state['visited_worlds']) or 'none'}")
    print(f"Queue: {', '.join(state['world_queue']) or 'empty (folder worlds next)'}")
    print(f"Beliefs: {len(state['beliefs'])}  Memories: {len(state['memories'])}")
    if state["memories"]:
        print("Last:", state["memories"][-1])

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    state = get_state()
    rng = random.Random()
    if cmd == "tick":
        print(tick(state, rng))
    elif cmd == "day":
        for _ in range(4):
            print(tick(state, rng))
    elif cmd == "jump":
        print(jump(state, rng) or "No world to jump to.")
    elif cmd == "worlds":
        print("Worlds:", ", ".join(list_slugs("worlds")))
        print("Characters:", ", ".join(list_slugs("characters")))
    else:
        status(state)

if __name__ == "__main__":
    main()
