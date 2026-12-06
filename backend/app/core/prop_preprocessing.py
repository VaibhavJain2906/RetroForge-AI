from typing import Tuple
import numpy as np
from PIL import Image
from app.schemas.props import PropPreprocessingConfig


def preprocess_prop_image(
    img: Image.Image,
    config: PropPreprocessingConfig,
) -> Tuple[Image.Image, PropPreprocessingConfig]:
    """
    Applies deterministic, aspect-ratio-preserving preprocessing for isolated pixel-art props.
    Records every operation in config.operations_applied.
    """
    ops = []
    work = img.convert("RGBA")
    ops.append(f"convert_rgba({work.width}x{work.height})")

    if config.remove_background:
        # Lightweight corner-keying only when image is fully opaque
        arr = np.array(work)
        if np.all(arr[..., 3] == 255):
            bg = arr[0, 0, :3].astype(np.int16)
            dist = np.abs(arr[..., :3].astype(np.int16) - bg).sum(axis=-1)
            mask = dist <= 12
            arr[mask, 3] = 0
            work = Image.fromarray(arr, mode="RGBA")
            ops.append("corner_background_keying(tol=12)")
        else:
            ops.append("remove_background_skipped(alpha_already_present)")

    if not config.preserve_transparency:
        bg_canvas = Image.new("RGBA", work.size, (240, 240, 240, 255))
        bg_canvas.alpha_composite(work)
        work = bg_canvas
        ops.append("composite_opaque_neutral_bg")

    if config.center_object:
        bbox = work.getbbox()
        if bbox:
            cropped = work.crop(bbox)
            ops.append(f"tight_alpha_crop({bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]})")
        else:
            cropped = work
    else:
        cropped = work

    # Nearest-neighbor upscaling for crisp pixel-art edges
    if config.upscale_factor > 1:
        new_w = cropped.width * config.upscale_factor
        new_h = cropped.height * config.upscale_factor
        cropped = cropped.resize((new_w, new_h), Image.Resampling.NEAREST)
        ops.append(f"nearest_upscale(x{config.upscale_factor}->{new_w}x{new_h})")

    # Aspect-ratio-preserving square canvas with configurable padding
    pad = config.padding_px
    if config.preserve_aspect_ratio:
        side = max(cropped.width, cropped.height) + 2 * pad
        canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        ox = (side - cropped.width) // 2
        oy = (side - cropped.height) // 2
        canvas.paste(cropped, (ox, oy), cropped)
        ops.append(f"center_square_pad(pad={pad},out={side}x{side})")
        out_img = canvas
    else:
        out_w = cropped.width + 2 * pad
        out_h = cropped.height + 2 * pad
        canvas = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        canvas.paste(cropped, (pad, pad), cropped)
        ops.append(f"pad(pad={pad},out={out_w}x{out_h})")
        out_img = canvas

    updated_cfg = config.model_copy(update={"operations_applied": ops})
    return out_img, updated_cfg
