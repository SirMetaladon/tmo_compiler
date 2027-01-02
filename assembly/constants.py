"""TMO assembler constants.

TMO Project. Author: Metaladon.
"""

from __future__ import annotations

TOOL_VERSION = "0.1.0"
ROUTE_SCHEMA = "tmo-assembly-route/1"
MANIFEST_SCHEMA = "tmo-onboard-manifest/1"

CELL_SIZE = 4080.0
GRID_CELLS = 8
WALL_THICKNESS = 16.0
WORLD_LIMIT = 16384.0
DEFAULT_VERTICAL_CLEARANCE = 115.0
JOINT_TOL = 0.001
FACE_TOL = 48.0
COVER_TOL = 2.0

# Center the 8x8 cell grid on the Hammer origin so a full map can fit in +/-16384.
GRID_ORIGIN = -0.5 * GRID_CELLS * CELL_SIZE

HEADING_TO_DEG = {
    "E": 0,
    "N": 90,
    "W": 180,
    "S": 270,
    "EAST": 0,
    "NORTH": 90,
    "WEST": 180,
    "SOUTH": 270,
}
DEG_TO_HEADING = {0: "E", 90: "N", 180: "W", 270: "S"}
HEADING_OUTWARD = {
    "E": (1, 0),
    "N": (0, 1),
    "W": (-1, 0),
    "S": (0, -1),
}

SKY_MATERIAL = "tools/toolsskybox"
NODRAW_MATERIAL = "tools/toolsnodraw"

LIMIT_BRUSHES = 8192
LIMIT_SIDES = 65536
LIMIT_DISPS = 2048
LIMIT_ENTITIES_VBSP = 4096
LIMIT_EDICTS_RUNTIME = 2048

MODULE_COLORS = (
    "220 120 80",
    "80 180 220",
    "120 210 120",
    "210 180 80",
    "190 120 220",
    "120 210 200",
)
