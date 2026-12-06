import io
import time
from typing import Dict, Any, Tuple, Optional, List
from PIL import Image
import numpy as np

from app.schemas.maps import NormalizedMap, NormalizedLayer, NormalizedTileCell
from app.schemas.generation import BaselineParams
from app.core.gltf_exporter import BinaryGLTFBuilder
from app.core.normal_depth import NormalDepthEngine

class ProceduralSceneBuilder:
    """
    Transforms normalized Tiled maps and PNG tilesets into textured 3D Binary GLTF (.glb) scenes.
    Handles UV atlas mapping, 8-way Tiled flip transformations, sub-pixel bleeding prevention,
    Sobel tangent-space normal maps, and geometry optimization (hidden face culling).
    """

    @staticmethod
    def compute_tile_uv(
        local_tile_id: int,
        img_w: int,
        img_h: int,
        tile_w: int = 16,
        tile_h: int = 16,
        margin: int = 0,
        spacing: int = 0,
        flipped_h: bool = False,
        flipped_v: bool = False,
        flipped_d: bool = False
    ) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float], Tuple[float, float]]:
        """
        Calculates exact texture coordinates for a tile within an atlas image.
        Applies Tiled horizontal, vertical, and diagonal flip transformations
        with sub-pixel inset to prevent texture bleeding.
        """
        cols = max(1, (img_w - 2 * margin + spacing) // (tile_w + spacing))
        col = local_tile_id % cols
        row = local_tile_id // cols

        px0 = margin + col * (tile_w + spacing)
        py0 = margin + row * (tile_h + spacing)
        px1 = px0 + tile_w
        py1 = py0 + tile_h

        # Sub-pixel boundary clamp (0.25px inset) to prevent texture bleeding during filtering
        inset = 0.25
        u0 = (px0 + inset) / img_w
        v0 = (py0 + inset) / img_h
        u1 = (px1 - inset) / img_w
        v1 = (py1 - inset) / img_h

        # Standard quad corner UVs in normalized unit coordinates:
        # p0: Top-Left (0,0), p1: Top-Right (1,0), p2: Bottom-Right (1,1), p3: Bottom-Left (0,1)
        corners = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        transformed_uvs = []

        for u_n, v_n in corners:
            # 1. Horizontal Flip (mirror along U)
            if flipped_h:
                u_n = 1.0 - u_n

            # 2. Vertical Flip (mirror along V)
            if flipped_v:
                v_n = 1.0 - v_n

            # 3. Diagonal Flip (transpose U and V)
            if flipped_d:
                u_n, v_n = v_n, u_n

            # Map from unit space to atlas coordinates
            u_atlas = u0 + u_n * (u1 - u0)
            v_atlas = v0 + v_n * (v1 - v0)
            transformed_uvs.append((round(u_atlas, 6), round(v_atlas, 6)))

        return (
            transformed_uvs[0],
            transformed_uvs[1],
            transformed_uvs[2],
            transformed_uvs[3]
        )

    @classmethod
    def build_scene(
        cls,
        normalized_map: NormalizedMap,
        params: BaselineParams,
        tileset_image: Optional[Image.Image] = None,
        tileset_meta: Optional[Dict[str, Any]] = None,
        custom_normal_image: Optional[Image.Image] = None,
        normal_provenance: str = "sobel_pseudo_relief",
        normal_scale: float = 1.0,
        normal_derivation_mode: str = "atlas_wide",
    ) -> Tuple[bytes, Dict[str, Any]]:
        """
        Synthesizes a complete 3D Binary GLTF scene from a normalized map.
        Supports both procedural Sobel pseudo-relief and learned-depth normal maps.
        Returns: (glb_bytes, generation_statistics)
        """
        start_time = time.perf_counter()

        # Prepare textures and normal maps
        base_color_bytes: Optional[bytes] = None
        normal_bytes: Optional[bytes] = None
        has_texture = False
        img_w, img_h = 64, 64
        tile_w, tile_h = normalized_map.tile_width, normalized_map.tile_height
        margin, spacing = 0, 0

        if tileset_image is not None:
            has_texture = True
            img_w, img_h = tileset_image.size
            if tileset_meta:
                tile_w = tileset_meta.get("tile_width", tile_w)
                tile_h = tileset_meta.get("tile_height", tile_h)
                margin = tileset_meta.get("margin", 0)
                spacing = tileset_meta.get("spacing", 0)

            # Export base color PNG
            bc_buf = io.BytesIO()
            tileset_image.save(bc_buf, format="PNG")
            base_color_bytes = bc_buf.getvalue()

            # Normal map selection: custom learned normal vs procedural Sobel
            if custom_normal_image is not None:
                nm_buf = io.BytesIO()
                custom_normal_image.save(nm_buf, format="PNG")
                normal_bytes = nm_buf.getvalue()
            elif params.generate_normals:
                if normal_derivation_mode == "tile_aware":
                    from app.core.normal_derivation import DepthNormalDeriver
                    import numpy as np
                    rgba_np = np.array(tileset_image.convert("RGBA"), dtype=np.uint8)
                    lum = (0.299 * rgba_np[:, :, 0] + 0.587 * rgba_np[:, :, 1] + 0.114 * rgba_np[:, :, 2]) / 255.0
                    _, normal_img = DepthNormalDeriver.derive_tile_aware_normals(
                        lum.astype(np.float32),
                        alpha_mask=rgba_np[:, :, 3],
                        tile_width=tile_w,
                        tile_height=tile_h,
                        strength=params.relief_strength,
                        smoothing_radius=0.5,
                    )
                else:
                    normal_engine = NormalDepthEngine(strength=params.relief_strength)
                    normal_img = normal_engine.generate_normals(tileset_image)
                nm_buf = io.BytesIO()
                normal_img.save(nm_buf, format="PNG")
                normal_bytes = nm_buf.getvalue()
                normal_provenance = "sobel_pseudo_relief"

        builder = BinaryGLTFBuilder(
            base_color_png=base_color_bytes,
            normal_png=normal_bytes,
            normal_provenance=normal_provenance,
            normal_scale=normal_scale,
            alpha_mode="MASK",
            alpha_cutoff=0.1,
            nearest_filter=True
        )

        map_w = normalized_map.map_width
        map_h = normalized_map.map_height

        # Precompute occupancy grids per layer for hidden-face culling
        # Key: (layer_idx, x, y) -> is_occupied
        occupancy: Dict[Tuple[int, int, int], bool] = {}
        for l_idx, layer in enumerate(normalized_map.layers):
            if not layer.visible:
                continue
            for cell in layer.tiles:
                if not cell.is_empty:
                    occupancy[(l_idx, cell.x, cell.y)] = True

        blocks_generated = 0

        for l_idx, layer in enumerate(normalized_map.layers):
            if not layer.visible:
                continue

            elevation = layer.elevation * params.extrusion_scale

            for cell in layer.tiles:
                if cell.is_empty:
                    continue

                x, y = cell.x, cell.y
                block_height = (1.0 if cell.is_collidable else 0.2) * params.extrusion_scale

                # Calculate UVs
                if has_texture:
                    top_uv = cls.compute_tile_uv(
                        local_tile_id=cell.local_tile_id,
                        img_w=img_w,
                        img_h=img_h,
                        tile_w=tile_w,
                        tile_h=tile_h,
                        margin=margin,
                        spacing=spacing,
                        flipped_h=cell.flipped_h,
                        flipped_v=cell.flipped_v,
                        flipped_d=cell.flipped_d
                    )
                    side_uv = top_uv  # Coherent texture mapping on block walls
                else:
                    top_uv = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
                    side_uv = top_uv

                cull_faces: Dict[str, bool] = {}
                if params.greedy_meshing:
                    # Hidden face culling against coplanar neighbor tiles
                    has_north = occupancy.get((l_idx, x, y - 1), False)
                    has_south = occupancy.get((l_idx, x, y + 1), False)
                    has_west  = occupancy.get((l_idx, x - 1, y), False)
                    has_east  = occupancy.get((l_idx, x + 1, y), False)

                    cull_faces = {
                        "north": has_north,
                        "south": has_south,
                        "west": has_west,
                        "east": has_east,
                        "bottom": (elevation <= 0.0)  # Cull bottom face on ground layer
                    }

                builder.add_cube(
                    x=float(x),
                    y=float(elevation),
                    z=float(y),
                    sx=1.0,
                    sy=float(block_height),
                    sz=1.0,
                    top_uv=top_uv,
                    side_uv=side_uv,
                    cull_faces=cull_faces
                )
                blocks_generated += 1

        glb_bytes = builder.build_glb()
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        stats = {
            "triangle_count": len(builder.indices) // 3,
            "vertex_count": len(builder.vertices) // 3,
            "glb_size_bytes": len(glb_bytes),
            "blocks_count": blocks_generated,
            "has_texture": has_texture,
            "has_normals": normal_bytes is not None,
            "optimization_enabled": params.greedy_meshing,
            "duration_ms": duration_ms
        }

        return glb_bytes, stats
