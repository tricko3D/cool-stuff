# Feedback on the CAD Khana skill

From building the [SIG MPX](../README.md) with [CAD Khana](https://github.com/cyberchitta/cad-khana) 0.2.0 at `99ef386` and build123d 0.13. The model has 28 exterior parts and 19 internal ones.

Claude Code did the build and wrote this feedback. It comes from the build history and the [saved CAD revisions](../source/history), some of which were rerun afterwards to confirm the findings. The raw session logs weren't available, so there is no exact error text or retry count.

## Wrong or misleading

### 1. Overlaps nobody asserted don't fail the check or get printed

The early revisions had `assert_no_interference` claims for 12 pairs of parts. Widening that to 33 pairs exposed 12 real overlaps.

Rerunning the saved revisions shows they were already in the JSON:

| Revision | Claims | Failed claims printed | Entries in `interferences[]` |
|---|---|---|---|
| [`09`](../source/history/09/cad/assembly.py) | 12 | 4 | 16 |
| [`10`](../source/history/10/cad/assembly.py) | 33 | 12 | 12 |

With no failing claim, the run is green. This small case, written afterwards, exits 0 with `status: "ok"` and no warnings, while `interferences[]` holds a 500 mm³ overlap between `a` and `b`:

```python
from build123d import Box, Pos
from cad_khana.mechanism.assembly import Assembly

assembly = (
    Assembly()
    .with_part("a", Box(10, 10, 10))
    .with_part("b", Pos(5, 0, 0) * Box(10, 10, 10))
    .with_part("c", Pos(50, 0, 0) * Box(5, 5, 5))
    .assert_no_interference("a", "c")
)
```

`SKILL.md` does say that exit 0 only covers the declared claims. But `references/workflow.md` says all `status: "ok"` means "design is clean", and the warnings list in `SKILL.md` has no kind for this.

**Suggestion:** add an `unasserted_interference` warning that names the pairs, and tell readers to check `interferences[]` on a green run.

### 2. `is_valid: true` missed bad geometry

The lower receiver had a face that would not triangulate. Nothing flagged it until the game mesh export. In [revision `31`](../source/history/31/cad/lower_parts.py) the part still reads as `is_valid` with one solid, but its loosest edge tolerance is 0.148 mm.

The build ended up with its own check on edge tolerance: `is_sound` in [`refscale.py`](../source/cad/refscale.py).

**Suggestion:** report the maximum edge tolerance and any untriangulated faces for each part, and warn above a threshold.

## Missing features

### 3. Sliding joints

`RevoluteJoint` is the only joint type. In this gun, 8 of the 13 joints slide, and the bolt also turns as it travels. `SKILL.md` lists sliders as a use case but doesn't mention the limit.

**Suggestion:** add a linear joint and a way to couple a slide with a rotation. Until then, state the limit in `SKILL.md`.

### 4. GLB export in metres

`export_glb` produced coordinates in millimetres, while glTF uses metres. The docs don't mention units. The build needed a script to rescale the file, [`export_lookdev_glb.py`](../source/cad/export_lookdev_glb.py). An early version of that script left one part 53 m from the gun. That bug was ours, but the script would not have been needed with an option in the exporter.

**Suggestion:** add a `units` or `scale` option and document the default.

### 5. Guidance for fillets on traced outlines

Outlines traced from drawings repeatedly broke fillets, offsets and booleans, especially on the grip. Refitting them as tangent lines and circular arcs fixed most of it: `with_minimum_radius` in [`outline.py`](../source/cad/outline.py).

**Suggestion:** add a short section to `references/build123d_quickref.md`. Its "Inputs built instead of refused" section is a natural place.

## Friction and retries

### 6. `gltf-transform` is easy to miss

`export_glb` needs `gltf-transform` on the `PATH`, even with `draco=False`, because the join pass always runs. In the skill, only `references/motion.md` says so. `references/install.md` and `khana status` don't mention it.

**Suggestion:** list it in `install.md` and report it in `khana status`.

### 7. `khana run` rejects script arguments

A STEP export failed for this reason and was switched to an environment variable. `references/cli.md` documents it, but the command list in `SKILL.md` doesn't.

**Suggestion:** add a few words to the `khana run` line in `SKILL.md`, or pass through anything after `--`.

## Our mistakes, not CAD Khana's

- A helper in our code hid fillets that failed or shrank, so several parts had missing rounding.
- The magazine and the stock strut came out as split solids and had to be rebuilt.
- We never tried `Motion` or `sweep`. Our own exact-solid sweep was too slow, so the 77 poses were checked on meshes in Blender.
- The skill asks for feedback to be logged as it happens. We didn't do that.
