"""TMO module standard constants and classification vocabularies.

TMO Project onboarding. Author: Metaladon.
"""

from __future__ import annotations

TOOL_VERSION = "0.1.0"
CELL_SIZE = 4080.0
WALL_THICKNESS = 16.0
HALF_CELL = CELL_SIZE / 2.0

# Tolerances used by rule-based classification. Values outside these ranges
# are reported for human review rather than guessed.
PLANE_TOL = 1.0
THIN_MIN = 2.0
THIN_MAX = 24.0
SLAB_MIN_XY = 2000.0
CENTER_TOL = 1.0
EDGE_NEAR = 128.0
STUB_GAP_TOL = 1.0
DT_NEAR = 256.0
OUTSIDE_TOL = 32.0
TEMP_OUTSIDE = 64.0

STUB_MODEL_TOKEN = "s0064_0fw_0pg_"
DT_MODEL_TOKEN = "m0fw_0fw_0fw_minr2048"
TRACK_MODEL_TOKEN = "trakpak3"

SKY_MATERIAL = "toolsskybox"
NODRAW_MATERIAL = "nodraw"

# Visgroup names that authors have used for mainline end stubs.
END_VISGROUP_NAMES = frozenset({
    "end",
    "ends",
    "endstub",
    "endstubs",
    "endtrack",
    "endtracks",
    "endblock",
    "endblocks",
})

# Visgroup names that often hold temporary extension geometry.
TEMP_VISGROUP_NAMES = frozenset({
    "end",
    "ends",
    "oldend",
    "jig",
    "testing",
    "fakecap",
    "seal",
    "skyboxcaps",
})

ENV_CLASSNAMES = frozenset({
    "light_environment",
    "env_sun",
    "env_fog_controller",
    "info_player_start",
    "sky_camera",
    "env_skypaint",
    "shadow_control",
    "env_tonemap_controller",
    "env_wind",
    "env_soundscape",
    "env_soundscape_proxy",
    "env_fade",
    "color_correction",
    "env_credits",
    "logic_autosave",
    "game_text",
})

# Track accessories that are not running-rail joints.
TRACK_IGNORE_TOKENS = (
    "racor",
    "bethlehem",
    "ballast",
    "grs_",
    "stand",
    "bumper",
    "lever",
)

TMO_VISGROUPS = (
    ("tmo_shell", "80 180 220"),
    ("tmo_stub_A", "220 80 80"),
    ("tmo_stub_B", "220 140 80"),
    ("tmo_dtconn_A", "180 80 220"),
    ("tmo_dtconn_B", "140 80 220"),
    ("tmo_temp", "220 200 40"),
    ("tmo_env", "80 220 120"),
    ("tmo_content", "160 160 160"),
)

MOVER_CLASSNAMES = frozenset({
    "func_tracktrain",
    "path_track",
    "trigger_teleport",
    "info_teleport_destination",
    "func_movelinear",
    "func_trackchange",
    "func_trackautochange",
})

CANONICAL_ORIGIN_DOC = (
    "Onboarded modules are translated so the snapped frame minimum is at "
    "X = 0, Y = 0 and the bottom of the shell floor is at Z = 0. Endpoint "
    "heights stay relative to that datum."
)

GAP_FILLER_TODO = (
    "TODO: trakpak3_rsg stock straights start at 32 units and no s0008 "
    "model was confirmed. Set gap_filler_model in settings.local.json or "
    "TMO_GAP_FILLER_MODEL before 8-unit stub gaps can be filled."
)
