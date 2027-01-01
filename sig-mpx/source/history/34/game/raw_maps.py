import sys

from pathlib import Path

import bpy
import numpy as np

source, target = (Path(value) for value in sys.argv[sys.argv.index("--") + 1 :])
for path in sorted(source.glob("*.png")):
    image = bpy.data.images.load(str(path))
    image.colorspace_settings.name = "Non-Color"
    width, height = image.size
    values = np.empty(width * height * image.channels, np.float32)
    image.pixels.foreach_get(values)
    channels = 1 if path.stem.endswith("_ao") else 3
    picture = np.flipud(values.reshape(height, width, image.channels)[..., :channels])
    (np.clip(picture, 0, 1) * 65535 + 0.5).astype("<u2").tofile(target / f"{path.stem}.u16")
    print("RAW", path.stem, image.depth, picture.reshape(-1, channels).mean(0).round(4))
