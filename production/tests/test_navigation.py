import pytest

from bmprod import navigation


def test_oak_routes_pass_through():
    nav = {"routes": {"entry": [[0, 0, 0], [1, 0, 0]]}}
    assert navigation.routes(nav) == {"entry": [[0, 0, 0], [1, 0, 0]]}


def test_majestic_anchor_graph_and_paths():
    nav = {"anchors": [{"id": "a", "position": [0, 0, 0]}, {"id": "b", "position": [1, 0, 0]},
                       {"id": "c", "position": [1, 0, 1]}],
           "bidirectionalLinks": [["a", "b"], ["c", "b"]]}
    r = navigation.routes(nav, {"tour": ["a", "b", "c"]})
    assert r["a--b"] == [[0, 0, 0], [1, 0, 0]] and r["b--c"] == [[1, 0, 0], [1, 0, 1]]
    assert r["tour"] == [[0, 0, 0], [1, 0, 0], [1, 0, 1]]
    with pytest.raises(navigation.NavigationError, match="no recorded link"):
        navigation.routes(nav, {"shortcut": ["a", "c"]})  # never invent a route through walls
    with pytest.raises(navigation.NavigationError, match="unknown anchors"):
        navigation.routes(nav, {"x": ["a", "zz"]})


def test_living_water_anchor_route():
    nav = {"anchors": {"p": [0, .35, 42], "q": [0, .35, 33]}, "route": ["p", "q"]}
    assert navigation.routes(nav)["route"] == [[0, .35, 42], [0, .35, 33]]
    assert navigation.routes(nav, {"in": ["q", "p"]})["in"] == [[0, .35, 33], [0, .35, 42]]  # no links: any order
