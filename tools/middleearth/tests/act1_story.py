#!/usr/bin/env python3
"""Regression test: Act I story start (STORY.md "Act I in detail").

1. Hobbit of the Shire: a Hobbit starts in Hobbiton with quest 101, allegiance 1, origin 1, act 1.
2. Quest 101: beating Ted Sandyman (Hunt) and coming back to Hobbiton completes it and issues quest 102.
3. The Black Rider (quest 102, Hunt): losing is an escape (onDefeat noPenalty: no life or gold lost, a dialog),
   the stage stays active and the rider comes back (fork fix in AdventureQuestController.updateQuestsLose);
   winning completes the stage.
4. Dunlending: a Dunlending starts in Dunland Town with quest 111, allegiance 2, origin 2, act 1.

Usage: tools/middleearth/tests/act1_story.py [--keep]  (own game unless one answers; DISPLAY_NUM)
"""
import sys
import time

from _harness import Fail, check, step, main, _start_duel, leave_duel

RIDER = "Black Rider"  # display name of "ME Story Black Rider Shire"


def close_dialogs(g):
    for _ in range(20):
        d = g.dialog()
        if not d:
            return
        opts = [o for o in d.get("options", []) if o.get("enabled")]
        if opts:
            g.choose(opts[0]["index"])
        else:
            g.close_dialog()
        time.sleep(0.3)


def quest(s, qid):
    q = [x for x in s["quests"] if x["id"] == qid]
    return q[0] if q else None


def to_overworld(g, x, y):
    if g.state()["location"].get("where") != "overworld":
        g.console("leave")
        time.sleep(2.5)
    g.teleport(x, y, unit="px")
    time.sleep(0.5)


def duel_hunt_target(g, name, timeout=90):
    """Walks around until the quest's hunt target shows up, then walks into it. Returns the duel state."""
    t_end = time.time() + timeout
    i = 0
    while time.time() < t_end:
        s = g.state(radius=3000)
        if s["scene"] == "DuelScene":
            d = _start_duel(g, 90)
            if name in [p["name"] for p in d["players"]]:
                return d
            step("a wandering enemy got there first: conceding")  # its loss penalty is refunded below
            g.duel("concede")
            leave_duel(g, 120)
            close_dialogs(g)
            g.console("heal full")
            g.console("give gold 200")
            continue
        if s["location"].get("where") != "overworld":  # walked into a POI on the way
            close_dialogs(g)
            g.console("leave")
            time.sleep(2.5)
            continue
        es = [o for o in s.get("objects", []) if o["type"] == "enemy"]
        target = [o for o in es if o.get("enemy") == name]
        others = [o for o in es if o.get("enemy") != name]
        if others and not target:
            g.console("remove enemy all")  # quest sprites come back by themselves, wanderers do not
        g.console("hide 30")
        if not target:  # quest sprites only spawn while the player moves
            p = s["location"]["pos"]["px"]
            try:
                g.walk(p["x"] + (60 if i % 2 else -60), p["y"], unit="px", timeout_ms=1500)
            except Exception:
                pass
            i += 1
            continue
        e = target[0]
        dx, dy = [(-24, 0), (24, 0), (0, -24), (0, 24)][i % 4]
        i += 1
        g.teleport(e["x"] + dx, e["y"] + dy, unit="px")
        try:
            g.walk(e["x"], e["y"], unit="px", timeout_ms=4000)
        except Exception:
            pass
    raise Fail("no duel with the hunt target %s" % name)


def win_hunt(g, name, attempts=3):
    """Duels the hunt target until a win (autoplay decides the duel; a loss is retried). Clears the dialogs after."""
    for attempt in range(attempts):
        duel_hunt_target(g, name)
        t_end = time.time() + 600
        while time.time() < t_end and g.state()["scene"] == "DuelScene" and not (g.state().get("duel") or {}).get("gameOver"):
            time.sleep(3)
        s = leave_duel(g, 120)
        lost = s["player"]["gold"] < 0 or "ditch" in (g.dialog() or {}).get("text", "")
        try:
            g.accept_reward()
        except Exception:
            pass
        close_dialogs(g)
        if not lost:
            return
        step("lost to %s (attempt %d), retrying" % (name, attempt + 1))
    raise Fail("could not beat %s" % name)


def run(g):
    step("new game: Hobbit")
    g.new_game(plane="MiddleEarth", name="Tester", race="Hobbit", difficulty="Normal", colors="G", mode="Constructed")
    g.wait("inMap=forest_capital.tmx", 30000)
    s = g.state()
    check(s["player"].get("origin") == "Hobbit of the Shire", "origin is %r" % s["player"].get("origin"))
    check((s["location"].get("poi") or {}).get("name") == "ME Hobbiton", "start POI %r" % s["location"].get("poi"))
    check(s.get("characterFlags", {}).get("allegiance") == 1, "flags %s" % s.get("characterFlags"))
    check(s.get("questFlags", {}).get("act") == 1, "flags %s" % s.get("questFlags"))
    q = quest(s, 101)
    check(q and q["stages"][0]["status"] == "ACTIVE", "quest 101 not active: %s" % s["quests"])
    d = g.dialog()
    check(d and "Green Dragon" in d.get("text", ""), "quest 101 prologue not shown: %s" % d)
    close_dialogs(g)
    step("in Hobbiton with quest 101")

    to_overworld(g, 4100, 12300)
    g.console("give life 200")
    win_hunt(g, "Ted Sandyman")
    check(quest(g.state(), 101)["stages"][0]["status"] == "COMPLETE", "beating Ted should complete stage 1")
    g.console("teleport to poi 'ME Hobbiton'")
    time.sleep(4)
    close_dialogs(g)
    s = g.state()
    check(quest(s, 101) is None and quest(s, 102) is not None, "quest 101 -> 102: %s" % [x["id"] for x in s["quests"]])
    step("Ted beaten, back at Bag End: quest 101 done, quest 102 issued")

    to_overworld(g, 4100, 12300)
    hp = g.state()["player"]
    duel_hunt_target(g, RIDER)
    g.duel("concede")
    s = leave_duel(g, 120)
    check(s["player"]["life"] == hp["life"] and s["player"]["gold"] == hp["gold"],
          "losing to the rider must cost nothing: %s -> %s" % (hp, s["player"]))
    d = g.dialog()
    check(d and "ditch" in d.get("text", ""), "escape dialog missing: %s" % d)
    close_dialogs(g)
    check(quest(g.state(), 102)["stages"][0]["status"] == "ACTIVE", "stage 1 must stay active after the escape")
    step("lost to the rider: no penalty, escape dialog, stage still active")

    win_hunt(g, RIDER)  # it must come back after every loss
    q = quest(g.state(), 102)
    check(q and q["stages"][0]["status"] == "COMPLETE", "beating the rider should complete stage 1: %s" % q)
    step("the rider came back; beating it completed stage 1")

    step("new game: Dunlending")
    g.new_game(plane="MiddleEarth", name="Tester", race="Dunlending", difficulty="Normal", colors="R", mode="Constructed")
    time.sleep(6)
    s = g.state()
    check(s["player"].get("origin") == "Dunlending", "origin is %r" % s["player"].get("origin"))
    check((s["location"].get("poi") or {}).get("name") == "ME Dunland Town", "start POI %r" % s["location"].get("poi"))
    check(s.get("characterFlags", {}).get("allegiance") == 2, "flags %s" % s.get("characterFlags"))
    check(quest(s, 111) is not None, "quest 111 not issued: %s" % [x["id"] for x in s["quests"]])
    check(quest(s, 101) is None and "Hobbit" not in str(s.get("characterFlags")), "Hobbit state leaked")
    step("Dunland Town with quest 111")


if __name__ == "__main__":
    sys.exit(main(run))
