"""
EPA NET MCP Bridge Service
==========================
Connects AI agents to EPANET water distribution network analysis.
Supports pipe sizing, nodal pressure head evaluation, Hazen-Williams solver,
and .inp file generation.
"""

import sys
import os
import json
import logging
from typing import Dict, Any, Optional
from http.server import HTTPServer, BaseHTTPRequestHandler

from .solver import WaterNetwork

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [EPANET-MCP] %(levelname)s: %(message)s"
)
logger = logging.getLogger("epanet_mcp")


class EPANETBridge:
    """Orchestrates water network modeling and hydraulic simulations."""

    def __init__(self):
        self.network = WaterNetwork()
        self._populate_sample_network()

    def _populate_sample_network(self):
        """Initializes a benchmark distribution loop for instantaneous querying."""
        self.network.add_reservoir("R1", total_head=60.0)
        self.network.add_junction("J1", elevation=15.0, base_demand=12.5)
        self.network.add_junction("J2", elevation=18.0, base_demand=18.0)
        self.network.add_junction("J3", elevation=12.0, base_demand=25.0)
        self.network.add_pipe("P1", "R1", "J1", length=500.0, diameter=300.0, roughness=130.0)
        self.network.add_pipe("P2", "J1", "J2", length=400.0, diameter=250.0, roughness=120.0)
        self.network.add_pipe("P3", "J2", "J3", length=350.0, diameter=200.0, roughness=120.0)
        self.network.add_pipe("P4", "J3", "J1", length=450.0, diameter=200.0, roughness=120.0)

    def get_network_info(self) -> Dict[str, Any]:
        """Queries network elements, total junctions, pipes, and total base demand."""
        return {
            "title": self.network.title,
            "junctions_count": len(self.network.junctions),
            "reservoirs_count": len(self.network.reservoirs),
            "pipes_count": len(self.network.pipes),
            "pumps_count": len(self.network.pumps),
            "total_demand_lps": sum(j["demand"] for j in self.network.junctions.values()),
            "total_pipe_length_m": sum(p["length"] for p in self.network.pipes.values())
        }

    def create_or_modify_network(
        self,
        junctions: Optional[list] = None,
        pipes: Optional[list] = None,
        reservoirs: Optional[list] = None,
        pumps: Optional[list] = None,
        reset: bool = False
    ) -> Dict[str, Any]:
        """Adds or updates junctions, pipes, pumps, and source reservoirs."""
        if reset:
            self.network = WaterNetwork()

        added_j = 0
        if junctions:
            for j in junctions:
                self.network.add_junction(
                    j_id=str(j.get("id")),
                    elevation=float(j.get("elevation", 0.0)),
                    base_demand=float(j.get("demand", 0.0))
                )
                added_j += 1

        added_r = 0
        if reservoirs:
            for r in reservoirs:
                self.network.add_reservoir(
                    r_id=str(r.get("id")),
                    total_head=float(r.get("total_head", 50.0))
                )
                added_r += 1

        added_p = 0
        if pipes:
            for p in pipes:
                self.network.add_pipe(
                    p_id=str(p.get("id")),
                    node1=str(p.get("node1")),
                    node2=str(p.get("node2")),
                    length=float(p.get("length", 100.0)),
                    diameter=float(p.get("diameter", 150.0)),
                    roughness=float(p.get("roughness", 130.0))
                )
                added_p += 1

        added_pumps = 0
        if pumps:
            for pump in pumps:
                self.network.add_pump(
                    pump_id=str(pump.get("id")),
                    node1=str(pump.get("node1")),
                    node2=str(pump.get("node2")),
                    head_gain=float(pump.get("head_gain", 30.0))
                )
                added_pumps += 1

        return {
            "success": True,
            "junctions_added": added_j,
            "pipes_added": added_p,
            "reservoirs_added": added_r,
            "pumps_added": added_pumps,
            "total_nodes": len(self.network.junctions) + len(self.network.reservoirs),
            "total_links": len(self.network.pipes) + len(self.network.pumps)
        }

    def run_hydraulic_simulation(self) -> Dict[str, Any]:
        """Runs hydraulic balance and Hazen-Williams head loss solver."""
        return self.network.solve_hydraulics()

    def get_simulation_results(self, filter_type: str = "all") -> Dict[str, Any]:
        """Returns computed nodal pressures or pipe flow velocities."""
        sim = self.network.solve_hydraulics()
        if filter_type == "junctions":
            return {"junction_results": sim["junction_results"]}
        elif filter_type == "pipes":
            return {"pipe_results": sim["pipe_results"]}
        return sim

    def export_inp(self) -> Dict[str, Any]:
        """Generates standard EPANET 2.2 INP file contents."""
        inp_text = self.network.export_inp()
        return {
            "success": True,
            "format": "EPANET 2.2 INP",
            "line_count": len(inp_text.splitlines()),
            "content": inp_text
        }


class EPANETMCPHandler(BaseHTTPRequestHandler):
    """HTTP JSON-RPC 2.0 Handler for EPANET MCP bridge."""
    bridge: EPANETBridge = None

    def log_message(self, format, *args):
        logger.debug("%s - - [%s] %s" % (self.client_address[0], self.log_date_time_string(), format % args))

    def do_GET(self):
        if self.path in ("/health", "/health/"):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            resp = {
                "status": "healthy",
                "service": "epanet-mcp",
                "network_loaded": True
            }
            self.wfile.write(json.dumps(resp).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path not in ("/mcp", "/mcp/"):
            self.send_response(404)
            self.end_headers()
            return

        content_len = int(self.headers.get("Content-Length", 0))
        post_body = self.rfile.read(content_len)

        try:
            req = json.loads(post_body.decode("utf-8"))
            req_id = req.get("id")
            method = req.get("method")
            params = req.get("params", {})

            if method == "tools/call":
                tool_name = params.get("name")
                args = params.get("arguments", {})

                if tool_name.startswith("epanet_"):
                    tool_name = tool_name[len("epanet_"):]

                if tool_name == "get_network_info":
                    data = self.bridge.get_network_info()
                elif tool_name == "create_or_modify_network":
                    data = self.bridge.create_or_modify_network(
                        junctions=args.get("junctions"),
                        pipes=args.get("pipes"),
                        reservoirs=args.get("reservoirs"),
                        pumps=args.get("pumps"),
                        reset=args.get("reset", False)
                    )
                elif tool_name == "run_hydraulic_simulation":
                    data = self.bridge.run_hydraulic_simulation()
                elif tool_name == "get_simulation_results":
                    data = self.bridge.get_simulation_results(
                        filter_type=args.get("filter_type", "all")
                    )
                elif tool_name == "export_inp":
                    data = self.bridge.export_inp()
                else:
                    data = {"error": f"Tool '{tool_name}' not implemented in EPANET bridge."}

                response_payload = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps(data, indent=2)}],
                        "isError": "error" in data
                    }
                }
            else:
                response_payload = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method '{method}' not supported."}
                }

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response_payload).encode("utf-8"))

        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32603, "message": str(e)}
            }
            self.wfile.write(json.dumps(err_resp).encode("utf-8"))


def register_in_gateway(port: int, pid: int) -> None:
    """Registers EPANET instance in %LOCALAPPDATA%\\AutodeskMCP\\registry.json."""
    app_data = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
    reg_dir = os.path.join(app_data, "AutodeskMCP")
    os.makedirs(reg_dir, exist_ok=True)
    reg_file = os.path.join(reg_dir, "registry.json")

    registry = {"instances": {}}
    if os.path.exists(reg_file):
        try:
            with open(reg_file, "r", encoding="utf-8") as f:
                registry = json.load(f)
        except Exception:
            registry = {"instances": {}}

    import datetime
    registry.setdefault("instances", {})["epanet"] = {
        "product": "EPA NET (Water Distribution & Hydraulics)",
        "host": "127.0.0.1",
        "port": port,
        "pid": pid,
        "protocol": "http",
        "endpoint": "/mcp",
        "health": "/health",
        "registered_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }

    try:
        with open(reg_file, "w", encoding="utf-8") as f:
            json.dump(registry, f, indent=2)
        logger.info(f"Registered EPANET MCP Bridge on port {port} (PID {pid}) in {reg_file}")
    except Exception as e:
        logger.warning(f"Failed to write registry entry: {e}")


def run_server(host: str = "127.0.0.1", preferred_port: int = 8094) -> None:
    """Runs the EPANET MCP Bridge HTTP server with dynamic port fallback."""
    bridge = EPANETBridge()
    EPANETMCPHandler.bridge = bridge

    server = None
    actual_port = preferred_port
    try:
        server = HTTPServer((host, preferred_port), EPANETMCPHandler)
    except OSError:
        logger.info(f"Port {preferred_port} in use, acquiring dynamic ephemeral port...")
        server = HTTPServer((host, 0), EPANETMCPHandler)
        actual_port = server.server_port

    register_in_gateway(actual_port, os.getpid())
    logger.info(f"EPA NET MCP Bridge listening at http://{host}:{actual_port}/mcp")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down EPANET MCP bridge...")
        server.server_close()
