"""Project-owned maximum grant for an Axel group, independent of provider evidence."""

from pathlib import Path
from runpy import run_path


# Use the existing strict table reader without changing its pinned bytes.
_surfaces = run_path(str(Path(__file__).with_name("surfaces.py")))


def group_scope(text, binding, current, contract):
    """A versioned project declaration supplements an exact host-bound schema-2 row.

    axel-group-grant/v1 PROJECT_UUID BASE_ROUTE_PIN EFFECTIVE_AUDIENCE SURFACE
    """
    table = _surfaces["parse_surface_table"](text)
    marker = "axel-group-grant/v1"
    surface = current["surface"]
    declarations = [line.split() for line in text.splitlines() if line.startswith(marker + " ")]
    expected = [marker, binding["project"], binding["pin"], current["effective_audience"], surface]
    contract.require(declarations.count(expected) == 1 and table.schema == 2, "group-project-grant")
    row = table.get(surface)
    contract.require(row and row.host_binding != "manual", "group-project-surface")
    if current["effective_audience"] == "owner-only":
        contract.require(row.role == "Assistant" and row.read_scope == "project", "group-project-scope")
    else:
        contract.require(row.role in ("Assistant", "GroupAgent") and isinstance(row.read_scope, tuple), "group-project-scope")
    # A changed role, host registration or folder set invalidates cached work.
    return _surfaces["policy_digest"](row)
