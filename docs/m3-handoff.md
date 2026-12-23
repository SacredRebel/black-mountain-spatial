# The map hands a place to Lemuria Worlds (for lane W, task W4)

The Black Mountain map (`/twin/`) opens a building's real rooms, or another world through a portal, without throwing the
visitor out of the game.

## When the map is inside Lemuria Worlds

The map sees that its frame belongs to `https://worlds.lemuria.life` (or `https://lemuria-worlds.vercel.app`) and posts this
to `window.parent`, with that origin as the target:

```json
{"type": "lemuria:open", "v": 1, "path": "/worlds/skysea?from=black-mountain&portal=skysea",
 "from": {"map": "black-mountain", "portal": "skysea", "x": 5289.6, "y": 3232, "heading": 157}}
```

- `path` is always a path on Lemuria Worlds (it starts with `/`, never `//`): the page to open, with its search.
- `from.map` is always `black-mountain`. Then either `from.building` (a twin id like `b001`, or a site id like `s-l66-mw-02`)
  or `from.portal` (an id from `twin/data/portals.v1.json`). `x`, `y` (map metres) and `heading` (compass degrees, the way
  the visitor was walking) are there when known.

**What the game should do:** check `event.origin` is the map's origin (`https://black-mountain-spatial.vercel.app`), check
`type` and `v`, open `path` with its own router (so the menu stays), and answer within 700 ms:

```js
event.source.postMessage({type: 'lemuria:open-ack', path: event.data.path}, event.origin);
```

With no answer in 700 ms the map follows the link itself in `_top`, which is what it did before M3, so an older game
still works.

## When the map is on its own

It follows the link in the same tab. No message.

## Coming back

| Came from | The game's way back to the map | The map then |
|---|---|---|
| a portal | `https://black-mountain-spatial.vercel.app/twin/?portal=<id>` | stands the visitor 3.5 m in front of that arch, facing out |
| a twin building (`b…`) | `…/twin/?building=<id>&scenario=<phase>&enter=1` (the L60-07 contract, unchanged) | puts the visitor inside, at the same door |
| a site building (`s-…`) | `…/twin/?place=<id>` | flies to it and opens its card (a door for site buildings is lane W's next step: their door is in their own model) |

The portal ids are `living-earth`, `sanctuary`, `seven-worlds`, `skysea` and `future-earth`.
