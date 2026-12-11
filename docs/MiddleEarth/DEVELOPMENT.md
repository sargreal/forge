# Middle-earth plane: development guide

This guide is for anyone working on the Middle-earth adventure plane in this fork, people and agents alike.
Read [PLAN.md](PLAN.md) first: it holds the phase plan, the current status and the change log, and it has to be updated with every change.

> **Do not publish.** The plane uses Tolkien IP and stays in this fork. It is not meant for upstream. Don't open PRs to Card-Forge/forge with plane content.

## 1. Repository orientation

Forge is a multi-module Maven project (Java 17). Only a few parts matter for the adventure plane:

| Path | What it is |
| --- | --- |
| `forge-gui/res/adventure/MiddleEarth/` | **The plane itself (our content).** Pure data: JSON, Tiled maps, images. |
| `forge-gui/res/adventure/common/` | Shared adventure data. A plane falls back to it for every file it doesn't define. |
| `forge-gui/res/adventure/Innistrad/` | The best **template** for a single-set plane: own decks, enemies, heroes, items, structures and `allowedEditions`. |
| `forge-gui/res/adventure/common/maps/world/middleearth/` | Tiled world (`middleearth.world`) with region maps (Gondor, Mordor). Used by Phase 2. |
| `forge-gui/res/editions/*.txt` | Set lists. Our sets: `LTR`, `LTC`, `PLTC`, `HOB`, `HOC`. |
| `forge-gui/res/cardsfolder/` | Card scripts, one file per card. |
| `forge-gui-mobile/src/forge/adventure/` | **Adventure mode engine** (libGDX), shared by desktop and mobile. |
| `forge-gui-mobile-dev/` | Desktop launcher for the libGDX/adventure client. This is what we run. |
| `forge-gui-desktop/` | Classic Swing desktop client. Not used for adventure. |
| `docs/Adventure/*.md` | Upstream docs for the plane file formats. Read them before editing data. |
| `tools/middleearth/` | Our dev and test tooling (see §3). |

### Adventure engine map (`forge-gui-mobile/src/forge/adventure/`)

- `util/Config.java`: selects the plane (`settings.json` → `plane`) and resolves files. `Config.getFile(path)` tries `<plane>/path` first, then `common/path`.
- `data/*Data.java`: one class per JSON format (`ConfigData`, `WorldData`, `BiomeData`, `EnemyData`, `PointOfInterestData`, `ShopData`, `ItemData`, `AdventureQuestData`, `DifficultyData`, `RewardData`…). The JSON field names are exactly the Java field names.
- `world/World.java`: random world generation (biomes from noise and start points, POI placement, roads, minimap). Phase 2 (fixed Tiled world) mostly touches this.
- `stage/WorldStage.java`: renders the overworld and spawns enemies. `stage/MapStage.java` renders POI maps (towns and dungeons, which are Tiled `.tmx` files).
- `stage/ConsoleCommandInterpreter.java`: the in-game console (F9). This fork adds `exportMap`.
- `util/CardUtil.java`: card pools and decks. It honours `allowedEditions` (`getFullCardPool`, `getCardByName`, `ensureAllowedEdition`, `sanitizeCardPool`).
- `scene/*Scene.java`: UI screens (new game, shop, deck editor, duel…).

## 2. Build

```bash
tools/middleearth/game.sh build      # ≈1.5 min warm; builds forge-gui-mobile-dev and its dependencies
```

This produces `forge-gui-mobile-dev/target/forge-gui-mobile-dev-*-jar-with-dependencies.jar`.

Notes for the cloud sandbox:

- Maven needs `jitpack.io`. The `forge` cloud environment allows it.
- The script forces `-Dmaven.resolver.transport=wagon`. Maven's default HTTP transport drops jar downloads behind the sandbox proxy.
- After any change under `forge-gui-mobile/src` you must rebuild. Data-only changes under `forge-gui/res` don't need a rebuild, because the game reads `../forge-gui/res` at runtime.

### Python tools (uv)

Most Python tools (`gamectl.py`, `deckstrength.py`, `mear_similarity.py`, `tests/`, `worldmap/sync_biome_boxes.py`) use only the standard library. The map scripts need Pillow (`make_reference_crops.py`) or numpy (`make_biome_palette.py`) and declare it inline (PEP 723), so with [uv](https://docs.astral.sh/uv/) no setup is needed:

```bash
uv run tools/middleearth/worldmap/make_reference_crops.py   # fetches Pillow into a cached env automatically
```

For a persistent environment (IDE, REPL): `uv sync --project tools/middleearth` creates `tools/middleearth/.venv` (gitignored), then `uv run --project tools/middleearth python <script>`.

## 3. Testing

There are two layers of tests, and both must pass (or not get worse) before you commit.

### 3.1 Headless data check (fast, about 10 s)

```bash
tools/middleearth/check.sh           # summary
tools/middleearth/check.sh -v        # list every off-pool card per deck
tools/middleearth/check.sh Innistrad # check another plane for comparison
```

`tools/middleearth/PlaneCheck.java` boots the card database headlessly, loads the plane through the real `Config`, and checks the following:

1. **Strict parse** of `config.json`, `world.json`, every biome, and the enemies, POIs, shops, items and quests files. Unknown fields are errors, so typos like `staringMoney` get caught.
2. **References**: duplicate biome names are an error. Enemy or POI names in biomes that don't exist are warnings, because the game silently ignores them.
3. **Card pool**: starter decks and the decks of every enemy the plane spawns are measured against `allowedEditions`. A card is *off-pool* if it has no printing in an allowed set.
4. **Printing resolution**: the unique card pool and the reprint replacement (`ensureAllowedEdition`) only give allowed printings. This guards issue #1.
5. **Story data** (§4.2): every flag condition (dialog `flag`, stage `condition`, reward and POI `condition`, `spawnCondition` in maps) has a key, a known scope and op and a byte value; `enemyOverrides` name known enemies and modes; origins name known races, colour ids, POIs and intro quests. Unknown flag *keys* are fine. Run 2 adds: the `add*Flag` actions (key, min ≤ max), `runCommand` against the allowlist, `endGame` (title or text, image exists) in every dialog (maps, quests, item `dialogOnUse`, enemy `onDefeat`), config `statusFlags` and `flagEffects`, item `locked`/`lockCondition`, quest `condition`.

The exit code is non-zero on errors. Warnings are the content backlog. Track their count in PLAN.md.

### 3.1b Offline layout simulator (seconds)

```bash
J=forge-gui-mobile-dev/target/forge-gui-mobile-dev-2.0.17-SNAPSHOT-jar-with-dependencies.jar
java -cp $J tools/middleearth/WorldSim.java forge-gui/res/adventure/MiddleEarth 0 .me-test/sim.png 20
```

This is a replica of `World.generateNew`'s biome painting and POI placement, using the engine's own noise class. It runs N seeds and reports the following: placement reruns, POIs that were dropped or are unreachable from the start, and biome coverage in percent. Use it before `smoke` when you change biomes or POIs. It is a replica, so confirm the final result with `smoke`.

With `world.json` → `worldMap` (the Tiled world, see §4.1) WorldSim doesn't simulate placement. It reads biomes and POIs from the tmx or `.world` with the engine's own parser and reports chunk problems (gaps, overlaps, objects outside their chunk), POIs outside their biome, overlapping POIs (closer than 2 tiles), POI objects without a `points_of_interest.json` entry, a missing start, and POIs that are unreachable from `Spawn` (over land, the roads, from the `Roads` layers where a chunk has one, and the hidden POI paths). It ends with `problems: N` (exit code 1 if N > 0). The seed and run-count arguments are ignored.

### 3.2 GUI smoke test (about 1 min)

```bash
tools/middleearth/game.sh smoke
```

This starts the real game under Xvfb, starts a new game through the dev API (§3.5), closes the intro dialog, leaves with the console `leave`, and writes the following to `.me-test/` (gitignored):

- `smoke-overworld.png`: a screenshot of the overworld.
- `smoke-world/`: the world exported with `exportWorldTmx` as a Tiled world (`.world`, chunks, tileset, overview). Two smoke runs of a plane with `worldMap` must give byte-identical files (`diff -r`).
- `smoke-worldmap.png`: the **whole generated world** (4000×4000, from the `exportMap` console command). Use it to judge biome layout against the Middle-earth map.
- `game.log`, and a summary of exceptions and POI-placement retries.

To look at screenshots, downscale them first:
`python3 -c "from PIL import Image; Image.open('.me-test/smoke-worldmap.png').resize((800,800)).save('.me-test/wm.png')"`

### 3.3 Driving the game by hand or from scripts

Prefer the dev API (§3.5): it moves the player, picks dialog options and reports state as text. The xdotool building blocks below are the fallback for UI the API doesn't cover. `tools/middleearth/game.sh` has these (screen is 1280×720, origin top-left):

```bash
G=tools/middleearth/game.sh
$G start [plane]          # Xvfb :$DISPLAY_NUM + game with the dev API; isolated game home in $OUT_DIR/home
$G api                    # the dev API port (8700 + DISPLAY_NUM)
$G wait-menu              # waits for the adventure title menu
$G click 533 87           # New Game   (title menu)
$G click 1115 447         # Start      (character creation)
$G skip-dialog 12         # Return advances dialog options
$G console leave "give gold 500" "spawn enemy Bandit"   # F9 console, see docs/Adventure/Console-and-cheats.md
$G key e                  # deck screen; i = inventory, m = map, Escape = back, w/a/s/d = move
$G hold d 2               # walk east for 2 s
$G shot .me-test/x.png    # screenshot
$G errors                 # exceptions in the log
$G stop
```

Play-testing: press F9 and type `god` (or `god 600`): double speed, walk through obstacles, enemies ignore you, full heal. `debug map` lets you drag on the minimap to fast-travel.

Useful console commands: `leave` (exit a POI), `teleport to X Y`, `fly 30`, `hide 60`, `spawn enemy <name>`, `give card <name>`, `give set LTR`, `listPOI`, `exportMap [file]`, `exportWorldTmx [file]` (Tiled world, §4.1), `sanitize editions`, `teleport to poi 'ME Hobbiton'`, `flag set|advance|get|check …` (flags and flag conditions, §4.2).

**Save data:** the game runs with `user.home=$OUT_DIR/home`, so settings and saves are in `.me-test/home/.forge/adventure/`. `check.sh` uses `.me-test/check-home`. Neither touches the real `~/.forge`.

### 3.4 Deck strength testing (AI vs AI)

`tools/middleearth/deckstrength.sh` rates a deck by letting Forge's AI play it against a **gauntlet** of reference decks, with the AI on both sides. The default gauntlet is the two official *LTR Starter Kit* decks in `forge-gui/res/adventure/MiddleEarth/decks/reference/` (Gondor GW and Mordor BR, 60 cards, LTR/LTC printings). Decision D6: starter decks should score about 50% against them, and enemy decks get a tier from their score.

```bash
tools/middleearth/deckstrength.sh build                         # once: builds the engine jar (forge-gui-desktop), 3-5 min cold
tools/middleearth/deckstrength.sh my_deck.dck                   # 60-card deck: 60 games per gauntlet deck = 120 games
tools/middleearth/deckstrength.sh --g40 my_deck40.dck           # 40-card deck: against the 40-card cuts of the kits
tools/middleearth/deckstrength.sh -n 100 a.dck b.dck            # several candidates, more games
tools/middleearth/deckstrength.sh decks/starter/white_e.json    # adventure JSON deck: 3 generated samples (--samples)
tools/middleearth/deckstrength.sh --enemy-life enemy:Bandit     # enemy tier: enemy at its own life, gauntlet at 16
tools/middleearth/deckstrength.sh --round-robin -n 40 some/dir  # every deck in a directory against every other
tools/middleearth/deckstrength.sh -g other_refs/ my_deck.dck    # a different gauntlet
tools/middleearth/deckstrength.sh -h                            # all options
```

How it works:

- `deckstrength/deckstrength.py` builds the game list, runs **3 worker JVMs** (`-j`, keep it at 3 or less when other agents share the machine), restarts a worker that dies, and writes the report.
- `deckstrength/DeckSim.java` is the worker. It does what Forge's `forge-gui-desktop` `sim` mode does (`forge.view.SimulateMatch`), but every game is a fresh one-game match with a **fixed player on the play**: half of each pairing's games are on the play, half on the draw. (In `sim` mode the loser of the previous game goes first, so play/draw isn't controlled.) It loads the card database once per worker, and a game that runs past the timeout (`-t`, default 120 s) counts as a draw.
- `deckstrength/DeckExport.java` turns adventure `.json` decks and `enemy:<Name>` decks into `.dck` through `CardUtil.getDeck`, the same call the game uses. It needs the adventure jar (`game.sh build` or `FORGE_JAR`). JSON decks are generated randomly, so each sample is a different deck.
- Everything runs headless, with `user.home` under the run directory. Results go to `.me-test/deckstrength/<timestamp>/`: `summary.md`, `summary.csv` (one row per deck and opponent plus an `ALL` row), `games.csv` (one row per game), the exact decks played (`decks/`), and the worker logs. If a run is interrupted, run the same command with `-o <that dir>` to finish the remaining games.

Reading the result:

- **Score** = (wins + ½ draws) / games against the gauntlet. **50% = as strong as the official starter decks.** The report gives a 95% confidence interval. With the default 120 games (60 per gauntlet deck) it is about ±9 points, so use the default to screen decks and `-n 150` or more (±6) before a final decision. Differences under ~10 points between two decks are noise at the default.
- **Starter decks** (Rating column): 42–58% is *on par* and is the target. 30–42% is weaker and 58–70% stronger. Below 30% or above 70% is far off. A new starter deck should land on par, and preferably not above ~55%.
- **40 vs 60 cards:** the plane uses `minDeckSize: 40`, while the kits have 60 cards. A smaller deck draws its best cards more often, and that is worth roughly **+8 to +15 points** (measured: proportional 40-card cuts of the kits score 60% and 66% against the 60-card originals). Rate **40-card decks with `--g40`**, which plays them against the 40-card cuts in `reference/size40/`. Use the 60-card gauntlet for 60-card decks. The bands are the same in both cases.
- **Enemy tiers:** use `--enemy-life enemy:<Name>`, or `--enemy-life --life <its life> deck.dck` for a deck that isn't in `enemies.json` yet. The enemy plays at its own `life` from `enemies.json`, and the gauntlet plays at 16 (the player's starting life on Easy). The Rating column then shows a tier: <45% easy, 45–60% normal, 60–75% hard, >75% elite/boss. These tiers are calibrated on upstream enemies: Bandit and Goblin (13 life) scored 27% and 48%, Abyssal Baron (30) 61%, and Adult Green Dragon (25) 72%. At 20 life on both sides, upstream "easy" and "hard" enemy decks all score 38–55%, so upstream difficulty comes mostly from enemy life, not from the deck.
- Also check *Avg turns* (Forge counts both players' turns: 18 turns is 9 rounds) and *Timeouts* (should be about 0; many timeouts mean the AI loops on some card). The *Sanity* section checks that the designated player went first and gives the on-the-play win rate (51–56% so far).
- **MEAR reprints** (WP2's custom edition) need nothing special. Run the harness from a tree that has `forge-gui/res/editions/Middle-earth Adventure Reprints.txt`, so that `Card|MEAR` lines resolve. The cards are existing cards, so strength doesn't depend on the printing.

Runtime: one game averages 1.6–2 s on an idle machine and about 3.7 s when other agents load all 4 cores (median 1.4–2.8 s, slowest 40 s; 1 timeout in 3,000 games). Each worker JVM needs about 10 s to start. The default run (one candidate, 120 games, 3 workers) takes **about 1.5 minutes on an idle machine and 3–4 minutes under load**. A round robin of n decks plays n(n−1)/2 pairings.

Caveats: this measures **AI vs AI** strength. Forge's AI plays some decks (aggro, simple creatures) much better than others (combo, complex triggers, decks that need restraint). Treat the rating as a guide for comparable decks, and play-test anything that lands near a band edge. Notes and measurements: [notes/wp1-deck-lab.md](notes/wp1-deck-lab.md).

### 3.5 Driving the game via the dev API

The adventure client has a **dev-only HTTP API** for agents and test scripts: start a game, walk, talk, pick dialog options, accept rewards and read the game state as text, without screenshots. It is off unless the JVM gets `-Dforge.devapi.port=N` (or env `FORGE_DEVAPI_PORT`), and it binds to `127.0.0.1` only. `game.sh start` turns it on at port **8700 + `DISPLAY_NUM`** (`game.sh api` prints it); `NO_DEVAPI=1 game.sh start` starts the normal game. Design and limits: [notes/tooling-devapi.md](notes/tooling-devapi.md).

With the API on, `game.sh start` also sets two options in the isolated game home: `UI_SELECTOR_MODE=Adventure` (the game opens Adventure mode directly, no Classic/Adventure chooser) and `disableWinLose` (duels return to the map without the win/lose screen).

**Client:** `tools/middleearth/gamectl.py` (standard library only) is a CLI and an importable module. It finds the port from `DISPLAY_NUM` (or `FORGE_DEVAPI_PORT`, or `--port`).

```bash
export DISPLAY_NUM=113                      # your own display number
G="python3 tools/middleearth/gamectl.py"
tools/middleearth/game.sh start && tools/middleearth/game.sh wait-menu
$G newgame --difficulty Normal --colors W --mode Constructed --name Tester   # returns when the first map is up
$G state                                     # summary: scene, player, position, quests, flags, dialog, objects
$G state --json                              # everything, raw
$G choose 0                                  # dialog option 0 (prints the next dialog page)
$G interact 69                               # walk into map object 69 (NPC/enemy, portal, chest, entry)
$G walk 12 30                                # walk to tile (12,30) with the map's pathfinding; --px for pixels
$G reward                                    # accept the reward screen ("done")
$G console "give gold 100"                   # console command, prints its output
$G wait onOverworld --timeout 20000
$G interact --poi Hobbiton                   # overworld: walk into a POI (id, name or display name)
$G duel autoplay                             # in a duel: the AI plays your side; or: duel concede
$G screenshot /abs/path/x.png                # for humans
```

**Coordinates:** libGDX coordinates, **y grows upward** (0 = bottom of the map / south of the world). `pos.px` is the player sprite's bottom-left corner; `pos.tile` = px / tile size (16). `walkTo`/`teleport` take tiles by default (`"unit": "px"` for pixels). The console's `teleport to X Y` takes **pixels** (= `pos.px`).

**Endpoints** (all `POST` with a JSON body, also `GET /state`; responses are JSON, errors have `"ok": false, "error"` and HTTP 4xx/5xx):

| Endpoint | Body | Does |
| --- | --- | --- |
| `/state` | `{radius?}` | Scene, transition flag, plane; player (life/max, gold, shards, deck name and size, difficulty, origin, respawnPOI); location (`map` file + POI or `overworld` + biome), position (px and tile); quests with their current stage; quest, character and map flags; the open `dialog` (speaker, text, options with index/label/enabled); a `modal` UI dialog; the `reward` screen (type, items); the `duel` (players, life, AI flag, turn, phase); `objects`: in a map every actor (id, type enemy/portal/entry/dialog/reward/shop, name/enemy, state of portals, target map, inactive/hidden/deleted, position, distance); on the overworld POIs (with `active`) and enemies within `radius` px (default 30 tiles), nearest first. On the overworld `location.biomeEnemies` is the biome's enemy list after `enemyOverrides`. `statusFlags`: each config status flag with `value`, `visible` and `hud` (the HUD label text, null while hidden). In a duel each player also has `startingLife`, `ringTempted`, `ringBearer`, `battlefield` and `command` (card names). |
| `/newGame` | `{plane?, name?, race?, gender?, difficulty?, colors?, mode?, origin?}` | Starts a new game with these choices through `NewGameScene` (nothing else clicked) and returns when the first map is shown. Values are names: difficulty `Easy/Normal/Hard…`, mode `Standard/Constructed/Chaos/Pile/Custom/Precon…`, colors a color id (`W`) or its name, gender `male/female`. `plane` only checks: the plane is fixed at startup (`game.sh start <plane>`). `origin` forces a `config.json` origin by name, hidden ones included (§4.2). |
| `/dialog/choose` | `{index}` | Clicks option N of the open map/quest dialog (or a modal dialog) like a tap. Disabled options are refused. |
| `/dialog/close` | `{}` | Hides the dialog without choosing (like the console's hack; quest chains may not continue). |
| `/reward/accept` | `{}` | Presses "done" on the reward screen until it closes. |
| `/walkTo` | `{x, y, unit?: "tile"\|"px", timeoutMs?, pathfinding?}` | Walks at normal speed (steers the on-screen joystick input), with the POI map's navigation graph. Returns `reason`: `arrived`, `blocked` (no progress for 1.5 s), `dialog`, `mapChanged`, `sceneChanged` (entered a POI, duel…), `timeout`. |
| `/interact` | `{objectId}` in a map, `{poi}` on the overworld | Walks into the object until its collision fires: talks to an NPC/enemy with a dialog, enters a portal/entry, picks up a reward, starts a duel. Same reasons as walkTo plus `touched` (contact, nothing happened, e.g. a closed portal) and `targetGone`. |
| `/teleport` | `{x, y, unit?}` | Instant move, for setup. |
| `/console` | `{command}` | Runs a console command, returns its output text. |
| `/key` | `{key, holdMs?}` | Raw key event to the current input processor (libGDX key names: `Escape`, `Enter`, `F9`, `W`). Movement keys are polled, so use `walkTo`, not `/key`, to move. |
| `/wait` | `{condition, timeoutMs}` | Polls until: `scene=<Class>`, `dialogOpen`, `dialogClosed`, `onOverworld`, `inMap[=<map file substring>]`, `quest=<id>`, `questStage=<questId>:<stageId>` or `questStage=<stage name text>`, `rewardOpen`, `duel`, `idle`. Returns `ok:false` on timeout. |
| `/screenshot` | `{path}` | Writes a PNG of the game window. |
| `/duel/concede`, `/duel/autoplay` | `{}` | In a duel: concede, or hand the human seat to Forge's AI (the AI then plays the whole game). Concede after turn 1 has begun: conceding during the coin flip can hang the game. |
| `/duel/popup` | `{}` | Presses OK on the duel's boss intro/insult popup (`/state` shows `duelPopup: true` while it is up). |
| `/inventory` | `{action?: list\|equip\|unequip\|drop\|sell, item?}` | The Inventory's equip toggle and delete button by item name; returns `done` and the item list (`name`, `slot`, `equipped`, `locked`, `questItem`). The engine has no item selling: `sell` is refused for locked items and an error otherwise. |

**Writing a test:** import the client and assert on `/state`. See `tools/middleearth/tests/intro_walkthrough.py` (≈35 s, about 15 API calls):

```python
import sys; sys.path.insert(0, "tools/middleearth"); import gamectl
g = gamectl.Game()
g.new_game(name="Tester", difficulty="Normal", colors="W", mode="Constructed")
g.wait("dialogOpen", 15000)
assert "Darkness" in g.dialog()["text"]
g.choose(0)
portal = g.objects(id=78)[0]; assert portal["state"] == "closed"
```

Put new GUI tests in `tools/middleearth/tests/` and list them in `tests/run_all.sh` (`check.sh`, the headless unit checks `tools/middleearth/FlagConditionCheck.java`, then every GUI test: `intro_walkthrough.py`, `origin_start.py`, `flags_and_world_state.py`, `corruption.py`, `boss_loss.py`, `locked_item.py`; exit code ≠ 0 on failure). `tests/_harness.py` has the shared start/stop/assert code for new tests, and `duel_with_spawn(g, enemy)` / `leave_duel(g)` to fight a named enemy on the world map. A test starts its own game with `game.sh start` when none answers on its port, and stops it at the end (`--keep` leaves it running for inspection).

## 4. Plane data: how-to

Read the upstream format docs in `docs/Adventure/` first (`Configure-Planes.md`, `Create-Enemies.md`, `Create-Rewards.md`, `Create-new-Maps.md`, `Towns-&-Capitals.md`, `Tutorial-*`).

- **Card pool**: `config.json` → `allowedEditions` (currently `LTR, LTC, PLTC, HOB, HOC`) restricts rewards, shops and printings. Fixed deck lists (`.dck` / `.json`) are *not* filtered. Only their printings are swapped, so every hand-made deck must use in-pool cards (check with `check.sh -v`). Secret Lair LotR cards live in the shared `SLD` set and can't be allowed without allowing all of SLD.
- **Custom card and token artwork** (flavor-named MEAR cards show the borrowed art): [ARTWORK.md](ARTWORK.md) says where pictures go and what engine change a repo-shipped folder needs.
- **Overrides**: to replace a common file, create the same relative path under `MiddleEarth/`. Common enemies, items and decks stay reachable for anything we don't override, so prefer plane-local copies with ME names.
- **Enemies**: `world/enemies.json` (plane-local once created). Biomes reference enemies by `getName()`, which is `nameOverride` if set, otherwise `name`. Decks go under `MiddleEarth/decks/...`. Sprites are `.atlas` + `.png` under `sprites/` (see `Create-Enemies.md`).
- **Biomes**: `world/biomes/*.json`, listed in `world/world.json` → `biomesNames`. `startPointX/Y` and `width/height` are fractions of the world. **Careful, the axes differ:** for biome `startPointY`, Y = 0 is **north** (top). For `world.json` `playerStartPosY` and POI `offsetY`, Y = 0 is **south**. The biome `name` must be unique, and it also selects the town name list (`world/town_names_<biome name>.txt`).
- **Fixed world (Phase 2b/2c):** `world.json` → `worldMap` = `world/middleearth/middleearth.world` (a Tiled world of chunk maps; a single `.tmx` also works) fixes every tile's biome, every POI (position, name, sprite variant), the player start and the generation seed. Edit it in Tiled, see §4.1. The older `biomeMap` PNG and its script `tools/middleearth/biomemap/make_biome_map.py` are retired: use them only to regenerate the world from scratch, which overwrites all manual edits (steps in the script header; background in [notes/phase2a-biome-map.md](notes/phase2a-biome-map.md)). Biome `startPointX/Y` and `width/height` are **derived from the painted tiles** (the WFC structures are anchored on that box, see §4.1 "Biome boxes"); the JSON values are only a fallback for unpainted biomes. Noise/distance weights and POI `offsetX/offsetY/radiusFactor` are unused with a world map.
- **Biome shapes (random generation):** non-square biomes with `structures` are fine since Phase 2a (the `BiomeStructure` loop bug is fixed).
- **POIs and towns**: `world/points_of_interest.json` gives the name, type, `map` (`.tmx`), sprite and count. Town names come from `world/town_names_<color>.txt`.
- **Validating JSON**: always run `check.sh`. The game itself often swallows parse errors (it falls back to defaults or skips entries).

### 4.1 Editing the world in Tiled

The world is a **Tiled world** in `forge-gui/res/adventure/MiddleEarth/world/middleearth/` (Phase 2c/2d): `middleearth.world` lists 64 chunk maps `chunk_<col>_<row>.tmx` (8×8 chunks of 150×150 tiles of 16 px, world 1200×1200; `chunk_0_0` is the north-west corner). To add space on any side: `python3 tools/middleearth/worldmap/resize_world.py --east N --north N ...` (the world must stay square), then re-export from the game, regenerate the crops and run the checks. The tilesets are in the same folder: `biomes.tsx` + `.png`, `roads.tsx` + `.png` (one road tile) and `clutter.tsx` + `clutter.png` (the trees, rocks and other map sprites, cut from `map_sprites.atlas`). `overview.tmx` is a generated low-res view of the whole world with the reference map. Format details: [notes/phase2c-tiled-world-chunks.md](notes/phase2c-tiled-world-chunks.md), [notes/phase2d1-roads-clutter.md](notes/phase2d1-roads-clutter.md) (and [phase2b](notes/phase2b-tiled-world.md)).

Layers of a chunk, bottom to top: `Biomes` (tiles), `Roads` (tiles), `Clutter` (tile objects), `Reference` (image, hidden), `POI` (objects).

1. In Tiled (1.10 or newer): **File → Open World…** → `middleearth.world`, then open any chunk (e.g. `chunk_1_2.tmx`, the Shire). The world has `onlyShowAdjacentMaps: true`: Tiled loads and shows only the current chunk and the 8 around it, so painting stays fast. Click into a neighbouring chunk to make it the current map (Tiled switches maps on click); the neighbourhood follows. To see more chunks at once, set `onlyShowAdjacentMaps` to `false` in the `.world` file (Tiled then loads all 36 chunks, which is as slow as the old single map when zoomed out).
2. **Biomes:** paint on the tile layer `Biomes` of each chunk with the tiles of the `biomes` tileset. Each tile is one biome, drawn in a distinct **editor colour** with a darker border and a 2–3 letter label (`SHI` = shire, `MM` = misty_mountains, …; see "Editor palette" below); the tile property `biome` holds the biome name, and the tile's Class (`type`) is the biome name too, so the Properties panel shows it for the selected tile. Painting a biome is all it takes: its structures (mountains, forests) follow the painted area (see "Biome boxes" below). Tile 0 (`ocean`, the `base` biome) is water: sea, lakes and rivers. Keep fords and bridges as land gaps. Painting across a chunk border needs two strokes, one per chunk.
3. **POIs:** layer `POI` of the chunk the POI is in, one point object per POI, coordinates **local to the chunk** (0–2400 px). The object **name** must be an entry of `points_of_interest.json` (e.g. `ME Hobbiton`, `ME Anduin Town`, `Cave`); the property `displayName` is the name shown in game (towns), `spriteIndex` (int, optional) picks the sprite variant. The object position is the POI sprite's bottom-left corner. To add a POI, copy an existing object (Ctrl+D) and change name and properties. To move a POI into another chunk, cut it (Ctrl+X) and paste it (Ctrl+V) into the other chunk's `POI` layer; an object dragged outside its own chunk is an error in `check.sh`. POIs are placed exactly where the objects are, also on water, so keep them on land in a biome that lists them.
4. **Start:** the object of type (class) `start` is the player start (in the Shire chunk). There must be exactly one in the whole world.
5. **Seed:** the map property `seed` is on `chunk_0_0.tmx` (Map → Map Properties) and nowhere else.
6. **Roads** (Phase 2d-1): tile layer `Roads`, painted with the single tile of the `roads` tileset (the game's road texture). Every non-empty cell is a road tile: the game draws the road there, and the tile gets no terrain variant, decoration or collision (it is walkable, also across water). Erase cells to remove a road. Roads should end at towns; nothing checks that they connect. The hidden POI-to-town paths (invisible, they only clear mountain/forest collision) are still generated from the POI positions.
7. **Clutter** (Phase 2d-1): object layer `Clutter`, one tile object per tree, rock, reed, shell… (about 50,000 in the world, 1,500–2,300 per land chunk). Pick a tile from the `clutter` tileset (Tiled shows the real sprite) and place it with **Insert Tile** (T); move, copy (Ctrl+D) or delete objects as usual. The object position is the sprite's bottom-left corner, like POIs; the tile property `sprite` (e.g. `WoodTree`, `MountainRock`) is what the game reads. A plain object with a `sprite` property works too. Clutter has no collision in the game; the generator never puts it on roads or structures, but you may. Note: the tileset has several variants per sprite (`variant` property). The game ignores the chosen tile and picks the variant from the position, so after moving an object the game may draw another variant of the same sprite; a re-export shows the variant the game uses.
8. **Reference** (Phase 2d-1): each chunk has a hidden image layer `Reference` (opacity 0.5) with its crop of the reference map (`docs/MiddleEarth/reference/chunks/chunk_<c>_<r>.png`, 16 px per tile, so it lines up 1:1 with the tiles). Toggle its visibility in the Layers panel while painting. The game ignores it, and the reference image is not shipped with the game. The crops are cut from the overview's placement (step 9): after moving the overview's `Reference` layer (or replacing the image), rerun `uv run tools/middleearth/worldmap/make_reference_crops.py` (~6 s; see "Python tools (uv)"); the chunk files don't change.
9. **Checking against the reference map:** open `overview.tmx` (not part of the world). One grid cell = one chunk, 1 px = 1 world tile. Layers: `Biomes` (image of the biome colours, locked), `Reference` (the image layer with `docs/MiddleEarth/reference/map-of-middle-earth.jpg`, opacity 0.6; move it with the Offset properties or the Select Layer tool, then save), `Chunks` (chunk names) and `POI` (labels). The overview is **generated and not read back**: change biomes and POIs in the chunks, then re-export (below) to refresh it. Only the `Reference` layer survives a re-export.
10. Save (keep the layer format base64 zlib, or CSV), then run `tools/middleearth/check.sh` (0 errors; it also checks that the chunks tile the world, that objects stay inside their chunk, that Clutter objects name existing sprites and that the Roads layers have the map's size), WorldSim (`problems: 0`; it uses the Roads layers for reachability) and `game.sh smoke`; look at `.me-test/smoke-worldmap.png`.

**Editor palette.** The tileset (`biomes.png`) and `overview.png` don't use the game's biome colours (many near-identical greens, greys and blues) but the editor palette `world/middleearth/biome_palette.json` (`{"<biome>": {"color": "#rrggbb", "label": "SHI"}}`; a plain `"#rrggbb"` value works too). The colours are editor-only: the game, its minimap and `exportMap` keep each biome JSON's `color`, and reading the map never looks at colours (tiles are matched by their `biome` property). The palette is generated by `uv run tools/middleearth/worldmap/make_biome_palette.py` (or `python3` with numpy): one colour per biome, as far apart as possible (greedy max-min CIEDE2000, closest pair reported), within a family range that keeps the map readable (ocean blue, mountains warm red/brown, forests green, Mordor and the shadow ranges dark or purple, Harad/deserts yellow-orange, grasslands light pastels, the northern waste white). It then rewrites only `biomes.tsx/.png` and `overview.png` with the engine's writer (`tools/middleearth/worldmap/BiomeTiles.java`, needs the fat jar); the chunks are not touched. Families and labels are at the top of the script; to pin a colour by hand, edit the JSON and run the script with `--keep`. A new biome without a palette entry gets its game colour. `exportWorldTmx` uses the palette next to the configured world map.

**Biome boxes.** With a world map, the game computes each biome's bounding box from its painted tiles when the map is loaded and uses it as the biome's `startPointX/Y` (box centre) and `width/height`, which is where its WFC structures are generated (`World.applyPaintedBiomeBoxes`). So there is nothing to update by hand after painting a biome somewhere new. The JSON values are only a fallback for unpainted biomes (logged); the full-world base biome (`width = height = 1`, the ocean) keeps its values, and random generation (no `worldMap`) is unchanged. `check.sh -v` lists the biomes whose JSON box differs from the painted one; `python3 tools/middleearth/worldmap/sync_biome_boxes.py` writes the painted boxes into the biome JSONs (only those four numbers), so the files match what the game uses. A biome's structures fill its whole box, so stray tiles far away stretch the box (and the structures) over everything in between; `check.sh` warns when a biome with structures spans more than 400×400 tiles (WFC time grows with the box area: Mordor's `black.png` takes about 1.4 s for its 231×193 box, about 10 s for 600×600).

**Deleting a layer** gives that part back to the generator: a chunk without a `Roads` layer gets the generated town-to-town roads on its tiles, a chunk without a `Clutter` layer gets the random clutter of the seed. The generated part is the same as before the layer existed (the generator still runs for the whole world and only keeps what falls into chunks without the layer), so deleting a freshly exported layer changes nothing in game. A re-export writes every layer again, filled from the current world.

Still generated at world creation, from `seed` (so it is the same in every new game): terrain variants (the noise-picked tile variants of each biome), WFC structures (mountains, forests, Mordor), the hidden paths from POIs to the nearest town, the biome transition borders, and roads/clutter of chunks that lack the layer. Changing `seed` gives different terrain and structures but the same layout, roads and clutter. Overworld enemy spawns stay random (they use the global random), and dungeon and town interiors keep varying per save (they are seeded from the save's own seed, which a world map does not replace). A `Terrain` layer for terrain variants and structures is planned (Phase 2d-2, see the phase2d1 notes).

To write the world back from a running game (e.g. after changes to the export, or to refresh `overview.tmx`), use the console: `exportWorldTmx /abs/path/forge-gui/res/adventure/MiddleEarth/world/middleearth` (a directory or a `.world` file; optional second argument: chunk size, default = the current chunk size). It rewrites the `.world`, all chunks (with the current roads and clutter), the three tilesets and the overview, and keeps the overview's `Reference` layer and each chunk's `Reference` layer (a chunk without one gets the default, pointing at its crop in `docs/`). `exportWorldTmx file.tmx` still writes one single map (a single `.tmx` in `worldMap` keeps working, layers included).

### 4.2 Story data reference

Fork features for story content (engine runs 1 and 2, see [notes/story-engine-run1.md](notes/story-engine-run1.md) and [notes/story-engine-run2.md](notes/story-engine-run2.md)). Everything here is optional: without these fields a plane behaves exactly as upstream. `check.sh` validates all of it.

#### Flags

| Kind | Lives | Set (dialog actions) | Read |
| --- | --- | --- | --- |
| quest | player, wiped by New Game+ / `resetQuests` | `setQuestFlag {key,val}`, `advanceQuestFlag: "key"`, `addQuestFlag {key,val,min,max}` | scope `quest` |
| character | player, permanent | `setCharacterFlag`, `advanceCharacterFlag`, `addCharacterFlag` | scope `character` |
| map | one POI map (its `PointOfInterestChanges`) | `setMapFlag`, `advanceMapFlag`, `addMapFlag` | scope `map` (0 outside that map) |

- Values are **bytes, -128..127**, stored as `Byte` in the save (the format is unchanged). `set` casts (`300` becomes `44`) and `advance` wraps (`127 + 1 = -128`). **Use `add*Flag` for meters**: it never wraps (below).
- **Setting a quest or character flag to 0 deletes it**, so "0" and "unset" are the same value. (Map flags keep a 0 entry; the old `checkMapFlag` sees it as set.)
- `advanceQuestFlag` / `advanceCharacterFlag` now wake `QuestFlag` / `CharacterFlag` stages exactly like `set*` (they used to be silent).
- Console (F9 or `gamectl.py console`): `flag set <quest|character|map> <key> <value>`, `flag advance <scope> <key>`, `flag add <scope> <key> <delta> [min] [max]`, `flag get <scope> <key>`, `flag check '<condition JSON>'` (single quotes around the JSON). They fire the same quest updates as the dialog actions.

#### Signed, clamped add (`addQuestFlag`, `addCharacterFlag`, `addMapFlag`)

```json
{ "addQuestFlag": { "key": "corruption", "val": 3, "min": 0, "max": 100 } }     // +3, at most 100
{ "addQuestFlag": { "key": "corruption", "val": -2, "min": 0, "max": 100 } }    // cleansing: -2, at least 0
```

- Dialog actions (map, quest and item dialogs, enemy `onDefeat`). `val` is the signed delta; `min`/`max` default to -128/127 and are capped to that range, so the value **clamps instead of wrapping**. An unset flag counts as 0.
- It writes through `set*Flag`, so `QuestFlag`/`CharacterFlag`/`MapFlag` stages and their `condition` wake exactly as after a set; reaching 0 deletes a quest/character flag. `addMapFlag` only works inside a map.

#### Flag conditions (`FlagCondition`)

One JSON format used everywhere below:

```json
{ "scope": "character", "key": "act", "op": ">=", "val": 2 }
{ "key": "metGandalf" }                                    // quest flag is set (default op "!=", val 0)
{ "scope": "map", "key": "gateOpen", "op": "=", "val": 1, "not": true }
{ "any": [ { "scope": "character", "key": "allegiance", "op": "=", "val": 2 },
           { "key": "corruption", "op": ">=", "val": 6 } ] }
[ { "key": "act", "op": ">=", "val": 2 }, { "key": "act", "op": "<", "val": 4 } ]   // array = all
```

- `scope`: `quest` (default), `character`, `map`. `op`: `=` `!=` `<` `<=` `>` `>=` (the upstream names `EQUALS`, `LESSTHAN`, `MORETHAN`, `LE_THAN`, `ME_THAN` work too). `val`: -128..127.
- **An unset flag reads as 0.** `not` inverts the whole node, so `{"key":"x","op":"<","val":3,"not":true}` is false for an unset `x`. Groups: `all` (AND) and `any` (OR) nest.
- **Pitfall: the upstream dialog conditions `getQuestFlag` / `getCharacterFlag` / `getMapFlag` keep their old meaning** (always false when the flag is unset, even with `not`). 69 upstream conditions rely on that, so it is not changed. Use the new `flag` field for new content.
- **Pitfall: `colorIdentity` (dialog condition) is inverted** (true when the player does *not* have the colours). Shandalar Old Border's intro uses it with `not: true`, so it stays as is. Write `"colorIdentity": "B", "not": true` to mean "the player is black".

Where conditions go:

| Where | Field | Effect |
| --- | --- | --- |
| Dialog `condition[]` entry (map dialogs, quest dialogs, items) | `"flag": {…}` | ANDed with the entry's other checks; the entry's own `not` inverts it too. |
| Quest stage with objective `QuestFlag`, `CharacterFlag` or `MapFlag` | `"condition": {…}` | Replaces `mapFlag >= mapFlagValue`: the stage completes as soon as the condition holds, also if it already holds when the stage activates. It completes wherever the player is (no POI check). |
| Biome | `enemyOverrides[].condition` | see below |
| Reward entry (shops, enemy drops, chests, `grantRewards`) | `"condition": {…}` | The entry gives nothing unless it holds. |
| POI (`points_of_interest.json`) | `"condition": {…}` | The POI is shown and enterable only while it holds. |
| Tiled map object | property `spawnCondition` (string) | The object is not created unless it holds. |
| `config.json` `statusFlags[]` | `showWhen` | The HUD readout is shown only while it holds (run 2). |
| `config.json` `flagEffects[]` | `condition` | The effect applies to the player's duels while it holds (run 2). |
| Item (`items.json`) | `lockCondition` | A `locked` item is locked only while it holds (run 2). |
| Quest (`quests.json`) | `condition` | Quest boards offer the side quest only while it holds (run 2). |

```json
{ "condition": [ { "flag": { "scope": "character", "key": "allegiance", "op": "=", "val": 2 } } ],
  "name": "We do not serve your kind.", "text": "…" }
```

#### Biome `enemyOverrides`

```json
"enemies": ["Hobbit Troublemaker", "Southern Ruffian", "Wild Wolves"],
"enemyOverrides": [
  { "condition": { "scope": "character", "key": "act", "op": ">=", "val": 2 }, "mode": "add",     "enemies": ["Black Rider"] },
  { "condition": { "scope": "character", "key": "act", "op": ">=", "val": 3 }, "mode": "replace", "enemies": ["Uruk-hai Warband", "Wild Wolves"] },
  { "condition": { "scope": "character", "key": "allegiance", "op": "=", "val": 2 }, "mode": "remove", "enemies": ["Uruk-hai Warband"] }
]
```

- **Every matching entry is applied, in list order**, to the biome's `enemies`: `add` appends, `replace` (default) discards everything before it, `remove` deletes names. So write acts in ascending order; a later matching `replace` wins. An entry without `condition` always applies.
- Evaluated on every spawn tick (overworld spawns and the random-enemy fallback in maps); the cached list is rebuilt when the set of matching entries changes. Spawn weight, difficulty and the quest extra spawns work as before.
- Unknown enemy names are `check.sh` errors (in the plain `enemies` list they stay warnings).
- `gamectl.py state` shows the current list as `biomeEnemies`.

#### Reward `condition`

```json
{ "type": "item", "count": 1, "itemName": "Lembas",
  "condition": { "scope": "character", "key": "act", "op": ">=", "val": 2 } }
```

- Checked when the entry is generated. **Shop stock is generated on the first visit of the shop per map visit** (and on restock) from the shop's seed, then kept until the player leaves the map; a flag change shows on the next entry into the town.
- Bought cards are remembered by stock index. A skipped entry shifts the indices (and the random draws) of the entries after it, so put conditioned entries **at the end** of a shop's `rewards`.

#### POIs: appear and disappear

```json
{ "name": "ME Helms Deep", …,
  "questFlagsToActivate":   [ { "key": "act", "val": 2 } ],
  "questFlagsToDeactivate": [ { "key": "act", "val": 4 } ],
  "condition": { "scope": "character", "key": "allegiance", "op": "!=", "val": 2 } }
```

- `questFlagsToActivate` (upstream): active only while every quest flag is `>= val`. `questFlagsToDeactivate` (fork): hidden once any quest flag is `>= val`. `condition` (fork): active only while it holds. An inactive POI is not drawn and cannot be entered.
- `"active": false` is now honoured (the POI is never shown); upstream ignored it and no plane sets it.
- Upstream quirk, unchanged: `questFlagsToActivate` is copied into the save at world creation and **not read back on load**, so after loading a save the POI is always active. The fork fields are read from `points_of_interest.json` each time and survive loads; prefer `condition` (`{"key":"act","op":">=","val":2}`) for new content.

#### `spawnCondition` on map objects

Any Tiled object with a `type` (enemy, dialog NPC, shop, inn, portal, entry, reward/chest, quest, arena, collision…) can carry a string property `spawnCondition` with a flag condition (object or array). The object is skipped when the map is loaded if it does not hold. Map flags read this map's flags.

```xml
<object id="63" template="../../obj/shop.tx" x="216" y="290">
  <properties>
    <property name="commonShopList" value="GreenItems"/>
    <property name="spawnCondition" value="{&quot;scope&quot;:&quot;character&quot;,&quot;key&quot;:&quot;allegiance&quot;,&quot;op&quot;:&quot;!=&quot;,&quot;val&quot;:2}"/>
  </properties>
</object>
```

(In Tiled just type `{"scope":"character","key":"allegiance","op":"!=","val":2}`; the editor escapes it.)

- Maps are rebuilt on every entry, so changes show the next time the player enters. To change a map while the player is inside, keep using `activateMapObject` / `deleteMapObject`.
- Use it for act variants of one town map (two NPC objects with opposite conditions), cameo NPCs, and inns or shops that refuse Shadow players. Don't condition the `entry` the player arrives through.
- A malformed condition is logged and ignored (the object spawns); `check.sh` reports it as an error.

#### Origins (`config.json` → `origins[]`)

```json
"origins": [
  { "name": "Dunland", "races": ["Dunlending"], "colors": ["B", "R"],
    "startPOI": "ME Dunland Town", "respawnPOI": "ME Dunland Town", "introQuest": "60",
    "characterFlags": { "allegiance": 2, "origin": 2 }, "questFlags": { "act": 1 } },
  { "name": "Wizard's Hollow", "startPOI": "Spawn", "introQuest": "28" }
]
```

- At new game the **first non-`hidden` origin whose `races` (heroes.json race names) and `colors` (config `colorIds`) match** the character creation choice is used; an empty list matches everything. Keep a catch-all entry last.
- It sets the flags, then enters `startPOI` (a `points_of_interest.json` name; the first placed POI of that name) with the intro dialogs of `introQuest`. Without `startPOI`, `startPosition: [x, y]` (world tiles, y grows north) starts on the world map; with neither, `Spawn`.
- `respawnPOI` (default: `startPOI`) replaces `Spawn` as the place a defeat at 0 life sends the player. The origin name and respawn POI are saved (`originName`, `respawnPOI`); older saves fall back to `Spawn`.
- New Game+ restarts the save's origin (saves without one: `Spawn` + quest 28).
- **No `origins` = upstream start** (POI `Spawn`, quest 28). The same applies when no origin matches.
- Middle-earth (Act I): `Hobbit of the Shire` (folk Hobbit → Hobbiton, quest 101) and `Dunlending` (folk Dunlending → Dunland Town, quest 111) come first and match by folk only; other folk get `Wizard's Hollow`. Tests that want the old start create a **Man**. The plane's `ui/new_game*.json` label the race picker "Folk".
- Story quests target places by `Story*` quest tags on the POI entries (e.g. `StoryBree`) with `anyPOI: true`, so generic POIs placed several times (Shire towns) all count. Story duels use quest-only enemies `ME Story …` (spawnRate 0) via `Hunt` stages; a Hunt target that wins comes back (fork fix).
- `hidden: true` origins are only used by name: `gamectl.py newgame --origin Test` (dev API `/newGame {origin}`). Middle-earth has `Wizard's Hollow` (today's start) and the hidden test origin `Test` (Hobbiton, fixture quest 9001).

#### HUD status flags (`config.json` → `statusFlags[]`)

```json
"statusFlags": [
  { "flag": "corruption", "label": "Shadow", "max": 100,
    "showWhen": { "key": "corruption", "op": ">", "val": 0 } }
]
```

- Each entry is a small label in the game HUD, below life, shards and gold (one row per entry): `[icon]label value[/max]`. It updates live (polled 4× a second), on the world map and in POI maps.
- Fields: `flag` (key, required), `scope` (`quest` default, `character`, `map`), `label` (default: the key), `icon` (optional skin icon name, written as `[+icon]`, e.g. `Shards`), `max` (> 0 shows `/max`), `hidden: true` (switch it off without deleting it), `showWhen` (a flag condition; hidden while it is false).
- Generic: any plane can show any flag. **No `statusFlags` = nothing shown.** Middle-earth shows the corruption meter ("Shadow", quest flag `corruption`, 0..100) once it is above 0 (STORY S5). To hide it later, set `"hidden": true` or a `showWhen` on a setting flag.
- `/state` → `statusFlags` (value, visible, HUD text).

#### Duel effects by flag (`config.json` → `flagEffects[]`)

```json
"flagEffects": [
  { "condition": { "key": "corruption", "op": ">=", "val": 40 },
    "effect": { "lifeModifier": -2, "startBattleScript": ["DB$ RingTemptsYou | SpellDescription$ The Ring tempts you."] } },
  { "condition": { "key": "corruption", "op": ">=", "val": 80 },
    "effect": { "startBattleScript": ["DB$ RingTemptsYou"], "opponent": { "lifeModifier": 5 } } }
]
```

- At every duel start, **every entry whose condition holds** adds its `effect` (an `EffectData`, as for items, `globalEffect` or enemies) to the **player**; its `opponent` block goes to the enemies. Tiers stack: write them as `>=` thresholds.
- Applied with the other layers (equipment, blessing, global, modifiers, biome, dungeon, enemy). Not in events/arenas with event rules (like run modifiers).
- `"DB$ RingTemptsYou"` in `startBattleScript` **works** (verified in a duel, `tests/corruption.py`): the player gets "The Ring" emblem in the command zone and chooses a ring-bearer when they have a creature; each line in the array is one script run after mulligans, so two lines tempt twice.

#### Non-fatal loss (enemy `onDefeat`)

```json
{ "name": "Sauron, the Eye", "boss": true, …,
  "onDefeat": {
    "noPenalty": true,
    "action": [ { "setQuestFlag": { "key": "sauronWon", "val": 1 } }, { "issueQuest": "71" } ],
    "dialog": { "text": "The Eye holds you. You live, because it wills it.",
                "options": [ { "name": "(Kneel)", "action": [ { "addQuestFlag": { "key": "corruption", "val": 20, "max": 100 } } ] } ] } } }
```

- A field of the enemy (`enemies.json`), so it works for world-map spawns, quest hunters and map enemies alike. Losing to it queues `action` (run at once, like an action-only dialog) and then `dialog` (needs `options`, else only its actions run) with the quest dialogs.
- `noPenalty: true`: no life/gold loss, no respawn at 0 life, no boss "defeated" popup, no run-modifier card loss. On the world map the enemy is removed as usual; in a map the player stays in the map and the enemy is removed for this visit (no dungeon exit). The boss insult popup still shows (`bossInsult` text). Without `noPenalty` the actions run on top of the normal penalty.
- Normal enemies are unchanged. Quest `Defeat`/`Hunt` stages still fail on a loss and show their `failureDialog`.
- Why on the enemy and not on the quest stage: the penalty is applied by the post-duel code, which knows the enemy, not the stage; the Sauron/Ring duels are the same encounter wherever they happen; stage-level loss handling (`failureDialog`) already exists for quest branching.

#### Locked items (`items.json` → `locked`, `lockCondition`)

```json
{ "name": "The One Ring", "equipmentSlot": "Neck", "unique": true, "locked": true,
  "lockCondition": { "scope": "character", "key": "ringBearer", "op": "=", "val": 1 }, … }
```

- While locked (`locked: true` and `lockCondition`, if any, holds): it can't be unequipped, replaced in its slot by another item, dropped (Inventory delete button disabled, the equip button reads "Locked"), it never cracks after a defeat, and it stays equipped across deck loadout switches. The item description ends with a red "Locked" line.
- **Getting a locked item equips it** (replacing the item in its slot, unless that one is locked too).
- Dialog `removeItem` still removes it: that is how the story takes it away (Sauron takes the Ring).
- The engine has no item selling, so there is nothing to block there.
- The lock is read from `items.json` each time (saves keep a copy of each item), so changing the data affects existing saves.
- The One Ring is `locked: true` (STORY S9).

#### `runCommand` (dialog action)

```json
{ "runCommand": "teleport to poi 'ME Rivendell'" }
{ "runCommand": "spawn enemy 'Black Rider'" }
```

- Runs one console command from plane data. **Allowlist** (`ConsoleCommandInterpreter.DATA_COMMANDS`): `teleport to` (incl. `teleport to poi`), `spawn enemy`, `give gold|shards|item|card|quest`, `flag set|advance|add`, `heal`, `fullHeal`, `hide`, `sprint`, `remove enemy`. Anything else is refused and logged; `check.sh` reports it as an error.
- Risks: commands skip the normal rules (no cost checks, no quest bookkeeping beyond what the command does); `teleport to poi` enters the POI with a transition while the dialog closes; `give card` ignores the card pool. Prefer the dedicated actions (`addItem`, `addGold`, `issueQuest`, `set*Flag`) where one exists. Never add debug, file-writing or reset commands (`god`, `exportMap`, `resetQuests`, `leave`…) to the allowlist. Item `commandOnUse` (upstream) is not restricted.

#### Quest `condition` (side-quest pool)

```json
{ "id": 120, "name": "Orc raiders on the road", "condition": { "scope": "character", "key": "allegiance", "op": "!=", "val": 2 }, … }
```

- Town quest boards only offer side quests whose `condition` holds (no condition = always). If no side quest's condition holds, the board falls back to the whole pool (an empty pool crashes it).
- Story quests ignore it (they are issued by dialogs, which have their own conditions).

#### Ending screen (`endGame` dialog action)

```json
{ "endGame": { "title": "The New Dark Lord", "text": "The Eye is shut. Yours opens.", "image": "ui/endings/dark_lord.png", "flag": "ending" } }
```

- Sets the character flag `flag` (default `gameEnded`; empty = none) to 1 at once, then, once the current dialog is closed, shows a closing screen: optional picture, title, text, and **Continue playing** or **Main menu** (the adventure start screen, like the menu button; the game is not saved for you). Later content can check the flag. Use one flag per ending (or set an `ending` flag with `setCharacterFlag` in the same action list).

#### Test fixtures in the plane data

These exist only for the tests and are inert in normal play, because nothing sets `test_*` flags (run 2: `flagEffects` entry on `test_flag_effect`, item `Test Cursed Band` (`test_lock`, not sold anywhere), enemy `Test Boss Loss` (`spawnRate` 0, in no biome; its `onDefeat` also runs a refused `runCommand` and an `endGame` with flag `test_game_ended`)). Run 1: the hidden origin `Test` and quest 9001 (`storyQuest`, issued only by that origin), `enemyOverrides` in `biomes/shire.json` (`test_enemy_override`), Lembas in the `GreenItems` shop (`test_shop`), and `questFlagsToDeactivate` / `condition` on `ME Hobbiton` (`test_hide_poi`, `test_hide_poi_c`). The `spawnCondition` test patches `common/.../forest_capital.tmx` while it runs and restores it.

## 5. Keeping in sync with upstream

```bash
git remote add upstream https://github.com/Card-Forge/forge.git   # once
git fetch upstream master
git merge upstream/master
```

- Keep engine changes **small and isolated**, ideally new methods or new console commands, so merges stay cheap. List every engine change in PLAN.md → "Engine changes".
- The fork's early history (2024) merged upstream in a way that left a stale merge base. The 2026-11 sync merged upstream wholesale (`abe987d38`). Future merges should be normal.

## 6. Conventions

- Branch: `claude/happy-heisenberg-moqu93` (current dev branch) and `middleearth` (older base).
- Every change: update PLAN.md (status and change log), run `check.sh`, and run `game.sh smoke` if the change touches world generation or engine code.
- Agent budget (PLAN D11): routine content work runs on Sonnet, at most 2 agents in parallel, and each task is sized to finish in one run.
- Parallel agents: each one works in its own git worktree or branch and uses its own `DISPLAY_NUM` (for example 101, 102…). Data-only agents can skip the build: `export FORGE_JAR=/home/user/forge/forge-gui-mobile-dev/target/forge-gui-mobile-dev-2.0.17-SNAPSHOT-jar-with-dependencies.jar` (the main checkout's jar). It still reads the game data from the agent's own tree. Agents write their report to `docs/MiddleEarth/notes/<wp>.md` and don't edit PLAN.md.
- Parallel agents: split work by **disjoint files**, for example one agent per region's enemies or one on `World.java` for Phase 2. Shared files (`world.json`, `enemies.json`, PLAN.md) are edited by one agent at a time, or merged afterwards by the coordinator.
