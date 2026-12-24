# The new game menu on the map, row by row

What stood where, and where it is now. The menu is `twin/menu` (Lemuria Worlds has the same files, one fingerprint), its adapter for the map is `twin/menu-map.mjs`.

| | Before | Now | Walked by |
|---|---|---|---|
| ✓ | `#bottom` (Walk, Fly, Places, Layers, Tools), `#ow-btn` | gone. Tab or the Menu button; walking and flying are camera views | `menu-browser` |
| ✓ | `#right` with Places (search, kinds, districts, tours, more) | Map, Places | `m2-places`, `menu-browser` |
| ✓ | `#ow` Explore, `#ow-map` | search and status in Places; ways, routes and steps in Travel; the land itself is the map | `l70-traversal`, `menu-browser` |
| ✓ | `#ow-hud`, `#ow-compass` | goal and compass while walking | `menu-browser` |
| ✓ | `#pcard` | the card on the golden line | `m2-places` |
| ✓ | Layers: photo, model, map, light | Map, Layers; light also in Settings, Graphics | `menu-browser` |
| ✓ | Inspect, Numbers, Notes, Data, Guide, Save picture | Map, Study | `menu-browser` |
| ✓ | Today, Vision; "Proposals only" | the switch at the end of the second row; a row in Layers | `menu-browser` |
| ✓ | portal cards | Worlds | `m3-walk-in`, `menu-browser` |
| ✓ | guided walk, buildings found | Journey, Places found | `l70-journeys` |
| ✓ | `#notice`, About | said once on the first visit; then the line at the bottom, always readable; Study | `menu-browser` |
| ✓ | jump, run, dash, camera, prompt, here, floor, mini map, sound | walking parts, Settings | `m1`, `m4-up-close` |
| ✓ | `twin/explore.html` | stays as the accessible list, in the new colours | `spatial-browser-smoke` |

Old addresses (`?worlds=`, `?scenario=`, `?open=places&kind=`, `?building=`) open the right part. `?menu=new` is gone after the change-over.

Keys can be changed under Settings, Controls and are kept on the device. The welcome for invited guests works as before and stands over the menu until it is closed.
