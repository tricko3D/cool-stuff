import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "dist" / "artifact"
THREE = ROOT / "web" / "node_modules" / "three"
ADDONS = THREE / "examples" / "jsm"
IMPORT = re.compile(r"""(?:from|import)\s+['"]([^'"]+)['"]""")
FIRST_PUBLISH_BYTES = 60 * 1024 * 1024


def addon_files(sources):
    waiting = [ADDONS / name for text in sources for name in re.findall(r'"three/addons/([^"]+)"', text)]
    found = set()
    while waiting:
        file = waiting.pop().resolve()
        if file in found:
            continue
        found.add(file)
        waiting += [file.parent / name for name in IMPORT.findall(file.read_text()) if name.startswith(".")]
    return found


scripts = sorted((ROOT / "web" / "src").glob("*.js"))
three_files = addon_files([script.read_text() for script in scripts])
three_files |= {(THREE / name).resolve() for name in ("build/three.module.js", "build/three.core.js", "LICENSE")}
three_files |= {file.resolve() for file in (ADDONS / "libs" / "basis").iterdir()}
files = {name: ROOT / "web" / name for name in ("index.html", "style.css", "prompts.json")}
files |= {f"src/{script.name}": script for script in scripts}
files |= {f"three/{file.relative_to(THREE.resolve())}": file for file in three_files}
files |= {f"assets/{name}": ROOT / "assets" / name for name in ("mpx_lod0.glb", "mpx_internals.glb", "joints.json")}
textures = ROOT / "assets" / "textures"
files |= {f"assets/{file.relative_to(ROOT / 'assets')}": file for file in textures.rglob("*.ktx2") if "neutral" not in file.name}

shutil.rmtree(TARGET, ignore_errors=True)
batches, size = [[]], 0
for served, source in files.items():
    copy = TARGET / served
    copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, copy)
    size += source.stat().st_size
    if size > FIRST_PUBLISH_BYTES:
        batches.append([])
        size = source.stat().st_size
    batches[-1].append({"as": served, "path": str(copy)})
(TARGET.parent / "batches.json").write_text(json.dumps(batches, indent=1))
print([len(batch) for batch in batches])
