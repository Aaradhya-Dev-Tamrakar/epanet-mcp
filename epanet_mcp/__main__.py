"""
EPA NET MCP Bridge CLI Entrypoint
"""

import sys
import argparse
from .bridge import run_server, EPANETBridge


def main():
    parser = argparse.ArgumentParser(description="EPA NET Model Context Protocol (MCP) Bridge")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind")
    parser.add_argument("--port", type=int, default=8094, help="Preferred port (falls back to ephemeral)")
    parser.add_argument("--test", action="store_true", help="Execute rapid test simulation and exit")
    args = parser.parse_args()

    if args.test:
        bridge = EPANETBridge()
        info = bridge.get_network_info()
        sim = bridge.run_hydraulic_simulation()
        print("EPANET Network Info:")
        print(info)
        print("Simulation Summary:")
        print(f"Status: {sim['status']}, Total Demand: {sim['total_system_demand_lps']} LPS")
        return

    run_server(host=args.host, preferred_port=args.port)


if __name__ == "__main__":
    main()
