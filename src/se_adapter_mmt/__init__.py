"""MMT adapter for se-mapspec.

Connects MMT theory morphisms (views) to the MapSpec interfaces,
using a structural reader of MMT surface syntax.

USAGE
    uv run se-mapspec capabilities
    uv run se-mapspec inspect examples/inspection.toml

REQ: se-mapspec finds this adapter through the entry point declared
     in pyproject.toml; nothing imports this package by name.
"""

from se_adapter_mmt.adapter import ADAPTER, CONFIG, inspect_mmt
from se_adapter_mmt.structure import SYNTAX, read_document

__all__ = ["ADAPTER", "CONFIG", "SYNTAX", "inspect_mmt", "read_document"]
