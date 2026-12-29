# AutoCAD LISP utilities

These two source scripts are supplied by the project owner, preserved unchanged.

Use only in a supported AutoCAD desktop environment; the scripts rely on Visual LISP/ActiveX features, so full Windows AutoCAD is the intended trial environment. Compatibility and execution in AutoCAD have not been verified here. Always work on a duplicate DWG, preserve the original, and inspect resulting geometry/properties before saving.

## CLR_Change specific objects.lsp

1. In AutoCAD, open a **copy** of a drawing.
2. Enter `APPLOAD`, choose `CLR_Change specific objects.lsp`, and load it.
3. Select desired objects and enter `CLR`.
4. Follow the prompts for ACI/ByLayer/ByBlock and optional operations.

By default the script targets selected objects and their attributes. Enabling block-definition recoloring or layer-color changes can affect unselected objects throughout the drawing, because they share those definitions or layers. It can strip inline MText/attribute color overrides and hatch background overrides. Use caution with xrefs, locked layers and company CAD standards.

## PL2SPLINE_EXACT.lsp

1. Open a **copy** of a drawing.
2. `APPLOAD` the script and enter `PL2SPLINE`.
3. Select sample planar polylines. Review the resulting geometry in detail.

**Destructive by default:** the original supplied source sets `delOld` to true and issues `entdel` after attempting spline creation; the original may be deleted even if creation fails. It does not preserve exact curved segments: arcs are approximated by linear segments, with a nominal angular subdivision parameter. Closed polylines, elevations/OCS, bulges, nonplanar geometry, spline knot/control-point properties and entity attributes can contain edge cases. Verify geometry, length, dimensions and source entity preservation as appropriate before applying to real work. Do not run on production drawings without independent testing and backup.

No DWG, client data, credentials, or third-party LISP source is included.
