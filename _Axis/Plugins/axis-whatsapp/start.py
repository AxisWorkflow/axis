"""Start-up report of the axis-whatsapp Plugin: one line, starts nothing. Runs from this folder."""
import importlib.util
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
from pathlib import Path
import sys

here = Path(__file__).resolve()
spec = importlib.util.spec_from_file_location("axel_plugin_start", here.parents[2] / "Resources" / "axel-plugin-start.py")
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)
sys.exit(report.main(here.parents[3], "axis-whatsapp", "WhatsApp"))
