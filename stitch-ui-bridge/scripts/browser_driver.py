from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from stitch_ui_bridge.browser import probe_cdp_endpoint


if __name__ == "__main__":
    print(probe_cdp_endpoint("http://127.0.0.1:9222"))
