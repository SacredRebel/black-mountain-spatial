# Finding places, and other communities

The Lemuria globe stays the only world map. This pack adds two small files so any land can be found and opened without a new one.

## One land: `destination.json`

Each community publishes one file at its own address. Schema `bmr-destination/1`:

| field | rule |
|---|---|
| `id` | lower-case words joined by hyphens, never changed |
| `name`, `status`, `summary` | plain text; `status` says what is real, proposed or approved |
| `centre`, `bounds` | WGS 84 degrees; the centre lies inside the bounds |
| `acres`, `acres_basis` | the figure and where it comes from |
| `links.map` | https address of its own map; required |
| `links.globe`, `links.world`, `links.text` | https, optional: its place on the Lemuria globe, its walk-in world, its text version |

## Many lands: `twin/data/destination-index.json`

One line per community: its `id` and the address of its descriptor. **Adding a community is one line here and one file there.**
A descriptor that is missing, broken or has a different `id` is skipped; the others still load. Up to 500 are read.

## Inside a land

The Places tab searches proposed areas, viewpoints, what already exists on the ground, the 199 concept structures, and drawn
designs that have no place yet. Every place with a position has a link: `/twin/?place=b105`, `?place=area-g`, `?place=water-pond`.
Designs without a position are listed but cannot be opened on the map.

## What this does not do

It does not write to the Playground atlas or register anything on the globe. The globe lane can read `destination.json` when it
chooses to. Only Black Mountain is listed today; no other community has been invented to fill the list.
