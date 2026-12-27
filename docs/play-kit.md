# The play kit (`twin/play/`)

One camera and controls kit for every world. It uses plain ES modules with no framework and no dependency. It works with three 0.170 (here) and 0.176 (Lemuria Worlds), because it never imports three: a world passes in positions and two questions, `solid(x, y, z)` and `floor(x, z)`.

| File | What it does |
|---|---|
| `input.mjs` | Keyboard by physical key code, mouse and pointer lock, gamepad, and touch (a floating stick on the left 45 %, drag to look, pinch and wheel to zoom). Produces one action map per frame: move, look, jump, sprint, dash, crouch, camera, use, plus up/down for free fly. |
| `move.mjs` | The body before the movement kit, walked with `?walker=old`: idle, walk, run, sprint, jump, double jump, fall, land, dash (with a cooldown) and crouch. Includes coyote time and a jump buffer. |
| `camera.mjs` | Five views: behind (a spring arm that never passes through walls or ground), first person, bird's-eye, fly-around and free fly. Every change between views eases over 0.4 s. A double jump shakes the view and a dash leaves a streak. |
| `tuning.mjs` | Every number of the camera and the hands. The speeds come from `twin/movement/table.mjs`. |

The body itself moves with Lemuria's movement kit in `twin/movement/`, the same files as `app/src/movement/` in Lemuria Worlds, where they are changed (its `docs/MOVEMENT.md` says how). `twin/walk-kit.mjs` tells the kit where this land's ground, walls and steps are. The moves come from Lemuria Worlds; while they cannot be had, the clips of `walk-clips.mjs` walk on. `?moves=http://localhost:4173` takes them from a local copy.

## Controls

| Action | Keyboard / mouse | Gamepad | Phone |
|---|---|---|---|
| Move | W A S D or arrows | left stick | thumb anywhere on the left side |
| Look | drag, or click for pointer lock | right stick | drag on the right side |
| Jump / double jump | Space (twice) | A | Jump |
| Sprint | hold Shift | LB or L3 | Sprint (tap on, tap off) or double-tap forward |
| Dash | X | B | Dash |
| Crouch | hold Z | X | — |
| Change camera | C | Y | Camera |
| Use a door | E | RB | walk up to it |
| Zoom (views from above) | wheel | — | pinch |
| Free fly up / down | E / Q | — | — |

## Guides used, and what each changed

These were read in place from Claude-Code-Game-Studios (MIT, raw files only, nothing installed) and from the library's awesome-gamedev-agent-skills.

| Guide | What it asked for | What changed in the kit |
|---|---|---|
| gamedev `input-systems` | Actions, not keys; a **radial** deadzone, never per-axis; buffering and coyote time; toggle or hold for accessibility | The gamepad sticks now use a radial deadzone (`radial`), so diagonals are no longer clipped. On a phone, Sprint is a toggle (`aria-pressed`), so one thumb can steer while the other looks. Actions, the jump buffer and coyote time were already there. |
| gamedev `camera-systems` | Smoothing that does not depend on frame rate (`1 − e^(−k·dt)`); look kept separate from collision with a spring arm; the camera updated after the body moves | The spring arm now eases out with `1 − e^(−3·dt)` (before: `dt·3`, which was faster at low frame rates). The spring arm and the update order were already right. |
| gamedev `game-feel` | Shake as decaying **trauma**, shake = trauma², smooth sines rather than random jitter, moving the view and never the body; feedback scaled by how important the event is | The double-jump "kick" (a plain dip) is now trauma: hits add to it, it decays linearly, and it moves only the camera. The dash streak and the landing dip stay. Reduced motion turns all of it off. |
| Game Studios `walking-sim` chipset (the closest genre to open-land exploration) | A gentle walk, holding a key goes faster, a sway that can be switched off, landmarks that pull the walk on, footsteps that sound different by surface | Walk, run and sprint have their own speeds. Bob and sway are off under reduced motion. Landmarks and footstep sound were already in Black Mountain's walk. |
| Game Studios `interaction-pattern-library … standard-controls` | Touch targets of at least 44–48 pt; a visible label and an accessible name; toasts with `role="status"` that never carry the only copy of something you must act on | The phone pads are 60 px (Jump 76 px) with `aria-label`s. The hint and the camera name go to `#found` (`role="status"`, `aria-live="polite"`), and the camera button's label is always visible as well. |
| Game Studios `playtest-report`, `ux-review`, `engines/web` (Playwright with a game hook) | A first-impressions check ("understood the controls?"), every input method covered, a Playwright check that drives the game through a hook | See below. |

## The playtest checklist as automated checks

`tests/play-kit.test.mjs` (`node --test`) covers:

- jump, a single double jump, and no third jump in the air;
- the coyote window and the jump buffer;
- the dash cooldown;
- walk, run and sprint speeds;
- all five views cycle and ease with no NaN;
- leaving free fly drops you under the camera;
- the deadzone is radial;
- the camera behaves the same at 30 and 144 fps;
- the shake fades, and stays off under reduced motion;
- the Sprint toggle.

`tests/v20-b2-immersive-regression.test.mjs` checks that held input clears when the walk is interrupted, and that Jump comes back on a phone after a guided walk ends.

The page is driven through its hook (`window.__twin.play`, `.rig`, `.body`), the way the web engine's Playwright pattern drives `window.game`. That browser run covers:

- each view (with a screenshot), checked for NaN;
- a double jump in the page, reaching 1.15–1.23 m;
- a dash of 3.3 m followed by its cooldown;
- crouch lowering the eye;
- the four phone pads (display and size);
- Jump returning after a guided walk.

## Not done yet

- **Rebinding** (input-systems asks for it to be first-class). The bindings are data (`KEYS`, passed in as `bind`), but there is no screen for changing them yet.
- **Crouch has no pose.** It lowers the eye and slows the walk.
- **Phones have no crouch button.**
