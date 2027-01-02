"""TMO Project map assembler.

Author: Metaladon.

Places onboarded TrackPack Modular modules from a route file, mates joints,
and writes an assembled VMF plus a report. Original and onboarded module
files stay untouched.
"""

from .pipeline import assemble_route

__all__ = ["assemble_route"]
__version__ = "0.1.0"
