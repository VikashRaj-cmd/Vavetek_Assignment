import math

from tools.metrics import compute_route_metrics


def test_compute_route_metrics_sample_case_a_routes():
    obstacles = [{"id": "O1", "min": [4, 3, 0], "max": [6, 7, 5]}]

    r1 = [[1, 5, 2], [3.4, 7.6, 2], [6.6, 7.6, 2], [9, 5, 2]]
    r2 = [[1, 5, 2], [3.4, 2.2, 2], [6.6, 2.2, 2], [9, 5, 2]]
    r3 = [[1, 5, 2], [3.2, 5, 5.8], [6.8, 5, 5.8], [9, 5, 2]]

    m1 = compute_route_metrics(r1, obstacles)
    m2 = compute_route_metrics(r2, obstacles)
    m3 = compute_route_metrics(r3, obstacles)

    assert math.isclose(m1["length_m"], 10.277, abs_tol=0.01)
    assert math.isclose(m1["min_clearance_m"], 0.6, abs_tol=0.01)
    assert math.isclose(m2["length_m"], 10.576, abs_tol=0.01)
    assert math.isclose(m2["min_clearance_m"], 0.8, abs_tol=0.01)
    assert math.isclose(m3["length_m"], 12.382, abs_tol=0.01)
    assert math.isclose(m3["min_clearance_m"], 0.8, abs_tol=0.01)
