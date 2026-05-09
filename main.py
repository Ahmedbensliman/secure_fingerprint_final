"""
SecurePrint — Entry Point
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from ui.main_window import launch

if __name__ == "__main__":
    launch()
