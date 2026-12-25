# EPA NET MCP Bridge (`epanet-mcp`)

<img src="docs/logo.svg" alt="epanet-mcp logo" width="120">

Universal Model Context Protocol (MCP) Bridge connecting AI coding agents (Claude Desktop, Google Antigravity, VS Code Copilot, Cursor) to **EPA NET** for water distribution network simulation, municipal pipeline sizing, hydraulic gradient calculation, and `.inp` model generation.

Part of the **Autodesk & Civil/Architecture Ecosystem** orchestrated via [`autodesk-mcp`](https://github.com/Aaradhya-Dev-Tamrakar/autodesk-mcp).

---

## 💧 Supported Capabilities & Tools

| MCP Tool | Description |
| :--- | :--- |
| `epanet_get_network_info` | Queries total junctions, source reservoirs, storage tanks, pipes, and total municipal base demand. |
| `epanet_create_or_modify_network` | Adds or updates junctions, distribution pipelines, booster pumps, and reservoirs. |
| `epanet_run_hydraulic_simulation` | Executes Hazen-Williams steady-state network balance solver. |
| `epanet_get_simulation_results` | Extracts nodal pressure heads (m / PSI), hydraulic gradelines, and pipe flow velocities (m/s). |
| `epanet_export_inp` | Serializes network geometry and parameters to official standard EPANET 2.2 `.inp` format. |

---

## ⚡ Architecture & Dynamic Port Discovery

`epanet-mcp` binds dynamically to an available port on startup and registers its endpoint and host PID in `%LOCALAPPDATA%\AutodeskMCP\registry.json`.

The central [`autodesk-mcp`](https://github.com/Aaradhya-Dev-Tamrakar/autodesk-mcp) gateway routes all `epanet_*` tool calls automatically to this active port.

```mermaid
flowchart LR
    AI[AI Client / Claude / Antigravity] -->|STDIO JSON-RPC| Gateway[autodesk-mcp Router]
    Gateway -->|Dynamic HTTP Port :8094/mcp| Bridge[epanet-mcp Service]
    Bridge -->|Hazen-Williams Solver / INP| Net[EPANET Hydraulic Engine]
```

---

## 🚀 Quick Start

### 1. Installation
```powershell
.\install.ps1
```

### 2. Launching Bridge
```powershell
python -m epanet_mcp
```

### 3. Running Unit Tests
```powershell
python -m pytest -v
```

---

## 📜 Version Control
All changes are synchronized via:
```powershell
.\sync.ps1 -m "feat(epanet): describe updates"
```
