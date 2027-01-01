"""TMO Project module onboarding.

Author: Metaladon.

Deterministic, rule-based intake for TrackPack Modular (TMO) Hammer VMFs.
Original contributor files stay untouched. Onboarding writes a separate
annotated copy plus a sidecar manifest that downstream TMO tools can trust.
"""

from .pipeline import onboard_path, onboard_vmf

__all__ = ["onboard_path", "onboard_vmf"]
__version__ = "0.1.0"
