"""
Unit tests for EPA NET MCP Bridge.
"""

import pytest
from epanet_mcp.bridge import EPANETBridge


@pytest.fixture
def bridge():
    return EPANETBridge()


def test_epanet_network_info(bridge):
    info = bridge.get_network_info()
    assert info["junctions_count"] == 3
    assert info["reservoirs_count"] == 1
    assert info["pipes_count"] == 4
    assert info["total_demand_lps"] > 0


def test_epanet_modify_network(bridge):
    res = bridge.create_or_modify_network(
        junctions=[{"id": "J4", "elevation": 20.0, "demand": 10.0}],
        pipes=[{"id": "P5", "node1": "J2", "node2": "J4", "length": 250.0, "diameter": 150.0}]
    )
    assert res["success"] is True
    assert res["junctions_added"] == 1
    assert res["pipes_added"] == 1


def test_epanet_hydraulic_simulation(bridge):
    sim = bridge.run_hydraulic_simulation()
    assert sim["status"] == "HYDRAULIC_SOLVED"
    assert "junction_results" in sim
    assert "pipe_results" in sim
    
    # Check junction pressures
    for j_id, j_data in sim["junction_results"].items():
        assert "pressure_head_m" in j_data
        assert "hydraulic_head_m" in j_data

    # Check pipe velocities and flow
    for p_id, p_data in sim["pipe_results"].items():
        assert p_data["velocity_ms"] > 0
        assert p_data["flow_lps"] > 0


def test_epanet_export_inp(bridge):
    exp = bridge.export_inp()
    assert exp["success"] is True
    assert "[JUNCTIONS]" in exp["content"]
    assert "[PIPES]" in exp["content"]
    assert "[RESERVOIRS]" in exp["content"]
