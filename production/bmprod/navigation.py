"""Normalise the navigation files the residence generators already write into named
polyline routes in glTF coordinates (x, y-up, z-south). Pure Python, used on the host
and inside Blender. Three existing shapes are read; none is rewritten:

  oak-sanctuary   {"routes": {name: [[x, y, z], ...]}}
  majestic        {"anchors": [{"id", "position"}], "bidirectionalLinks": [[a, b], ...]}
  living-water    {"anchors": {id: [x, y, z]}, "route": [id, ...]}

Anchor graphs become one two-point route per link ("a--b") plus any named anchor
paths given by the production ("paths": {name: [id, ...]}), which must follow links
when the file has links, so a route never crosses a wall the generator did not open.
"""
from __future__ import annotations


class NavigationError(ValueError):
    pass


def anchors_of(nav: dict) -> dict:
    raw = nav.get("anchors") or {}
    if isinstance(raw, dict):
        return {k: list(v) for k, v in raw.items()}
    return {a["id"]: list(a["position"]) for a in raw}


def links_of(nav: dict) -> set:
    return {frozenset(pair) for pair in nav.get("bidirectionalLinks", [])}


def routes(nav: dict, paths: dict | None = None) -> dict:
    """{route name: [glTF point, ...]} from any supported navigation shape."""
    out = {k: [list(p) for p in v] for k, v in (nav.get("routes") or {}).items()}
    anchors = anchors_of(nav)
    links = links_of(nav)
    for a, b in (tuple(sorted(pair)) for pair in links):
        out[f"{a}--{b}"] = [anchors[a], anchors[b]]
    if isinstance(nav.get("route"), list) and anchors:
        out.setdefault("route", [anchors[i] for i in nav["route"]])
    for name, ids in (paths or {}).items():
        unknown = [i for i in ids if i not in anchors]
        if unknown:
            raise NavigationError(f"path {name!r}: unknown anchors {unknown}")
        if links:
            gaps = [(a, b) for a, b in zip(ids, ids[1:]) if frozenset((a, b)) not in links]
            if gaps:
                raise NavigationError(f"path {name!r}: no recorded link for {gaps}")
        out[name] = [anchors[i] for i in ids]
    return out
