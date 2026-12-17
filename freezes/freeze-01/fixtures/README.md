# Fixtures

SYNTHETIC. Not produced by MMT.

`synthetic-examples/` imitates the layout and XML shapes MMT writes
for an archive (`content/`, `errors/mmt-omdoc/`), as read from MMT's source
at the pinned commit: `View.toNode`, `Constant.toNode`, `Error.toNode`
and `BuildTarget.getErrorFile`.
Its source references use 0-based lines, an assumption to be checked.

It exists only for engineering validation of the comparison instrument
(`tests/`). It is never evidence about MMT.
The first native run replaces assumptions with observations.
