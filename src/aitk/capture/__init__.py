"""
AITK Capture - Traffic interception
"""

import sys
from pathlib import Path

src_path = Path(__file__).parent.parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from aitk.capture.proxy import UniversalAICapture, addons

__all__ = ["UniversalAICapture", "addons"]
