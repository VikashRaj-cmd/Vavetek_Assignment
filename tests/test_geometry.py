import math

from tools.geometry import (
    distance,
    point_to_box_distance,
    routes_are_distinct,
    sample_polyline,
    segment_to_box_distance,
    polyline_length,
)


def test_distance_3d_basic():
    assert math.isclose(distance([0, 0, 0], [3, 4, 0]), 5.0, abs_tol=1e-9)
    assert math.isclose(distance([1, 2, 3], [1, 2, 6]), 3.0, abs_tol=1e-9)


def test_point_to_box_distance_outside_and_inside():
    box_min = [4, 3, 0]
    box_max = [6, 7, 5]
    # clearly outside
    assert math.isclose(point_to_box_distance([2, 5, 2], box_min, box_max), 2.0, abs_tol=1e-9)
    # on face (touching)
    assert math.isclose(point_to_box_distance([4, 5, 2], box_min, box_max), 0.0, abs_tol=1e-9)
    # inside
    assert math.isclose(point_to_box_distance([5, 5, 2], box_min, box_max), 0.0, abs_tol=1e-9)
    # above box corner
    d = point_to_box_distance([7, 8, 6], box_min, box_max)
    assert math.isclose(d, math.sqrt((1) ** 2 + (1) ** 2 + (1) ** 2), abs_tol=1e-9)


def test_segment_to_box_distance_crossing_and_clearance():
    box_min = [4, 3, 0]
    box_max = [6, 7, 5]
    # crosses through the box
    assert math.isclose(segment_to_box_distance([1, 5, 2], [9, 5, 2], box_min, box_max), 0.0, abs_tol=1e-9)
    # passes above box with 0.8m vertical clearance
    d = segment_to_box_distance([1, 5, 5.8], [9, 5, 5.8], box_min, box_max)
    assert math.isclose(d, 0.8, abs_tol=1e-6)
    # passes to +y side with 0.6m clearance (y=7.6 to box max y=7)
    d2 = segment_to_box_distance([3.4, 7.6, 2], [6.6, 7.6, 2], box_min, box_max)
    assert math.isclose(d2, 0.6, abs_tol=1e-6)


def test_polyline_length_and_sampling():
    route = [[0, 0, 0], [3, 4, 0], [3, 4, 4]]
    assert math.isclose(polyline_length(route), 9.0, abs_tol=1e-9)
    pts = sample_polyline(route, step=0.5)
    assert pts[0] == (0.0, 0.0, 0.0)
    assert pts[-1] == (3.0, 4.0, 4.0)
    # should include the joint
    assert (3.0, 4.0, 0.0) in pts


def test_routes_are_distinct_rule():
    # clearly different routes (side vs over)
    r_side = [[1, 5, 2], [3.4, 7.6, 2], [6.6, 7.6, 2], [9, 5, 2]]
    r_over = [[1, 5, 2], [3.2, 5, 5.8], [6.8, 5, 5.8], [9, 5, 2]]
    assert routes_are_distinct(r_side, r_over, min_separation_m=1.5, step=0.02) is True

    # nearly identical route (tiny wiggle) should NOT be distinct
    r_a = [[1, 5, 2], [3.4, 7.6, 2], [6.6, 7.6, 2], [9, 5, 2]]
    r_b = [[1, 5, 2], [3.4, 7.7, 2], [6.6, 7.7, 2], [9, 5, 2]]  # only 0.1m apart
    assert routes_are_distinct(r_a, r_b, min_separation_m=1.5, step=0.02) is False
