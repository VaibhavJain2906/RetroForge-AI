import base64
import json
import zlib
import gzip
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
from app.schemas.maps import (
    NormalizedMap,
    NormalizedLayer,
    NormalizedTileCell,
    NormalizedTilesetRef
)

# Tiled Bit Flags for 32-bit GIDs
FLIPPED_HORIZONTALLY_FLAG = 0x80000000
FLIPPED_VERTICALLY_FLAG   = 0x40000000
FLIPPED_DIAGONALLY_FLAG   = 0x20000000
ROTATE_HEX_120_FLAG       = 0x10000000
FLAGS_MASK                = 0xF0000000

MAX_MAP_DIMENSION = 512
MAX_TOTAL_CELLS = 262_144

class TiledMapParser:
    """
    Parses Tiled orthogonal maps from finite JSON or TMX XML formats.
    Resolves 1-based global tile IDs (GIDs), empty ID 0, tileset firstgid offsets,
    and flip transformations into a unified NormalizedMap representation.
    """

    @staticmethod
    def decode_gid(raw_gid: int) -> Tuple[int, bool, bool, bool]:
        """
        Strips flip flags from a 32-bit raw GID and extracts transformation booleans.
        Returns: (clean_gid, flipped_h, flipped_v, flipped_d)
        """
        flipped_h = bool(raw_gid & FLIPPED_HORIZONTALLY_FLAG)
        flipped_v = bool(raw_gid & FLIPPED_VERTICALLY_FLAG)
        flipped_d = bool(raw_gid & FLIPPED_DIAGONALLY_FLAG)
        clean_gid = raw_gid & ~FLAGS_MASK
        return clean_gid, flipped_h, flipped_v, flipped_d

    @staticmethod
    def resolve_tileset_for_gid(
        clean_gid: int,
        tilesets: List[NormalizedTilesetRef]
    ) -> Tuple[int, Optional[str]]:
        """
        Resolves a clean GID to its local tile ID and source tileset name based on firstgid.
        """
        if clean_gid == 0 or not tilesets:
            return 0, None

        # Sort tilesets by firstgid descending to find highest firstgid <= clean_gid
        sorted_ts = sorted(tilesets, key=lambda t: t.firstgid, reverse=True)
        for ts in sorted_ts:
            if clean_gid >= ts.firstgid:
                local_id = clean_gid - ts.firstgid
                return local_id, ts.name

        return clean_gid - 1, None

    @classmethod
    def parse_json(cls, raw_text: str) -> NormalizedMap:
        """Parses Tiled JSON map export."""
        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError as e:
            raise ValueError(f"Malformed JSON: {str(e)}")

        # Validate orientation
        orientation = data.get("orientation", "orthogonal").lower()
        if orientation != "orthogonal":
            raise ValueError(
                f"Unsupported map orientation '{orientation}'. Only finite 'orthogonal' maps are supported."
            )

        # Validate finite map constraint
        if data.get("infinite", False):
            raise ValueError("Infinite maps are not supported. Map must have finite width and height.")

        width = data.get("width")
        height = data.get("height")
        tile_width = data.get("tilewidth")
        tile_height = data.get("tileheight")

        if not (width and height and tile_width and tile_height):
            raise ValueError("Map missing required geometry attributes: width, height, tilewidth, tileheight")

        if width <= 0 or height <= 0 or tile_width <= 0 or tile_height <= 0:
            raise ValueError("Map and tile dimensions must be strictly positive integers")

        if width > MAX_MAP_DIMENSION or height > MAX_MAP_DIMENSION or (width * height) > MAX_TOTAL_CELLS:
            raise ValueError(
                f"Map dimensions ({width}x{height}) exceed maximum allowed threshold ({MAX_MAP_DIMENSION}x{MAX_MAP_DIMENSION})"
            )

        # Parse tilesets
        tileset_refs: List[NormalizedTilesetRef] = []
        raw_tilesets = data.get("tilesets", [])
        for ts in raw_tilesets:
            firstgid = ts.get("firstgid", 1)
            name = ts.get("name", Path(ts.get("source", "embedded_tileset")).stem)
            source = ts.get("source")
            tw = ts.get("tilewidth", tile_width)
            th = ts.get("tileheight", tile_height)
            tilecount = ts.get("tilecount")
            tileset_refs.append(NormalizedTilesetRef(
                name=name,
                firstgid=firstgid,
                tile_width=tw,
                tile_height=th,
                tile_count=tilecount,
                source=source
            ))

        # Parse layers
        normalized_layers: List[NormalizedLayer] = []
        raw_layers = data.get("layers", [])

        layer_order = 0
        for l in raw_layers:
            layer_type = l.get("type", "tilelayer")
            if layer_type != "tilelayer":
                continue  # Skip non-tile layers (object groups, image layers)

            l_name = l.get("name", f"layer_{layer_order}")
            l_width = l.get("width", width)
            l_height = l.get("height", height)
            visible = l.get("visible", True)
            opacity = float(l.get("opacity", 1.0))
            elevation = float(l.get("offsety", layer_order))

            raw_data = l.get("data", [])
            # If encoded as base64 string
            if isinstance(raw_data, str):
                encoding = l.get("encoding")
                compression = l.get("compression")
                raw_data = cls._decode_encoded_data(raw_data, encoding, compression)

            if len(raw_data) != (l_width * l_height):
                raise ValueError(
                    f"Layer '{l_name}' data length ({len(raw_data)}) does not match dimensions ({l_width}x{l_height})"
                )

            cells, grid = cls._build_cells_and_grid(
                raw_data, l_width, l_height, tileset_refs
            )

            normalized_layers.append(NormalizedLayer(
                id=l.get("id", layer_order + 1),
                name=l_name,
                elevation=elevation,
                visible=visible,
                opacity=opacity,
                width=l_width,
                height=l_height,
                tiles=cells,
                grid=grid
            ))
            layer_order += 1

        if not normalized_layers:
            raise ValueError("No valid tile layers found in the map.")

        return NormalizedMap(
            map_width=width,
            map_height=height,
            tile_width=tile_width,
            tile_height=tile_height,
            format="tiled_json",
            tilesets=tileset_refs,
            layers=normalized_layers,
            metadata={
                "tiledversion": data.get("tiledversion", "unknown"),
                "renderorder": data.get("renderorder", "right-down"),
                "compressionlevel": data.get("compressionlevel", -1),
                "transformations": {
                    "preserved_in_metadata": True,
                    "geometry_uv_transforms_applied": False,
                    "notice": "Stage 03 preserves 32-bit transformation flags (H/V/D) in NormalizedMap; UV and geometry transforms are scheduled for Stage 04 procedural synthesis."
                }
            }
        )

    @classmethod
    def parse_tmx(cls, raw_xml: str) -> NormalizedMap:
        """Parses Tiled TMX XML map export."""
        # Security: Prohibit XML DOCTYPE and external entity declarations (XXE protection)
        upper_xml = raw_xml.upper()
        if "<!DOCTYPE" in upper_xml or "<!ENTITY" in upper_xml:
            raise ValueError("Unsafe XML payload: DOCTYPE and external entity definitions are prohibited")

        try:
            root = ET.fromstring(raw_xml)
        except ET.ParseError as e:
            raise ValueError(f"Malformed TMX XML: {str(e)}")

        if root.tag != "map":
            raise ValueError("Invalid TMX: Root element must be <map>")

        orientation = root.attrib.get("orientation", "orthogonal").lower()
        if orientation != "orthogonal":
            raise ValueError(
                f"Unsupported map orientation '{orientation}'. Only finite 'orthogonal' maps are supported."
            )

        if root.attrib.get("infinite", "0") in ("1", "true"):
            raise ValueError("Infinite maps are not supported. Map must have finite width and height.")

        try:
            width = int(root.attrib["width"])
            height = int(root.attrib["height"])
            tile_width = int(root.attrib["tilewidth"])
            tile_height = int(root.attrib["tileheight"])
        except KeyError as ke:
            raise ValueError(f"TMX <map> missing required attribute: {str(ke)}")

        if width <= 0 or height <= 0 or tile_width <= 0 or tile_height <= 0:
            raise ValueError("TMX map and tile dimensions must be strictly positive integers")

        if width > MAX_MAP_DIMENSION or height > MAX_MAP_DIMENSION or (width * height) > MAX_TOTAL_CELLS:
            raise ValueError(
                f"TMX dimensions ({width}x{height}) exceed maximum allowed threshold ({MAX_MAP_DIMENSION}x{MAX_MAP_DIMENSION})"
            )

        # Parse tilesets
        tileset_refs: List[NormalizedTilesetRef] = []
        for ts_elem in root.findall("tileset"):
            firstgid = int(ts_elem.attrib.get("firstgid", 1))
            name = ts_elem.attrib.get("name", "tileset")
            source = ts_elem.attrib.get("source")
            tw = int(ts_elem.attrib.get("tilewidth", tile_width))
            th = int(ts_elem.attrib.get("tileheight", tile_height))
            tilecount = int(ts_elem.attrib["tilecount"]) if "tilecount" in ts_elem.attrib else None
            tileset_refs.append(NormalizedTilesetRef(
                name=name,
                firstgid=firstgid,
                tile_width=tw,
                tile_height=th,
                tile_count=tilecount,
                source=source
            ))

        # Parse layers
        normalized_layers: List[NormalizedLayer] = []
        layer_order = 0

        for layer_elem in root.findall("layer"):
            l_name = layer_elem.attrib.get("name", f"layer_{layer_order}")
            l_width = int(layer_elem.attrib.get("width", width))
            l_height = int(layer_elem.attrib.get("height", height))
            visible = layer_elem.attrib.get("visible", "1") not in ("0", "false")
            opacity = float(layer_elem.attrib.get("opacity", "1.0"))
            elevation = float(layer_order)

            data_elem = layer_elem.find("data")
            if data_elem is None:
                continue

            raw_data: List[int] = []
            encoding = data_elem.attrib.get("encoding")
            compression = data_elem.attrib.get("compression")

            if encoding == "csv":
                text = (data_elem.text or "").strip()
                if text:
                    raw_data = [int(v.strip()) for v in text.split(",") if v.strip()]
            elif encoding == "base64":
                text = (data_elem.text or "").strip()
                raw_data = cls._decode_encoded_data(text, "base64", compression)
            elif encoding is None:
                # Raw XML tile elements: <tile gid="1"/>
                for tile_elem in data_elem.findall("tile"):
                    gid_val = int(tile_elem.attrib.get("gid", 0))
                    raw_data.append(gid_val)
            else:
                raise ValueError(f"Unsupported TMX data encoding '{encoding}'. Supported: csv, base64, raw xml.")

            if len(raw_data) != (l_width * l_height):
                raise ValueError(
                    f"TMX Layer '{l_name}' data length ({len(raw_data)}) does not match {l_width}x{l_height}."
                )

            cells, grid = cls._build_cells_and_grid(
                raw_data, l_width, l_height, tileset_refs
            )

            normalized_layers.append(NormalizedLayer(
                id=int(layer_elem.attrib.get("id", layer_order + 1)),
                name=l_name,
                elevation=elevation,
                visible=visible,
                opacity=opacity,
                width=l_width,
                height=l_height,
                tiles=cells,
                grid=grid
            ))
            layer_order += 1

        if not normalized_layers:
            raise ValueError("No valid tile layers found in TMX map.")

        return NormalizedMap(
            map_width=width,
            map_height=height,
            tile_width=tile_width,
            tile_height=tile_height,
            format="tmx",
            tilesets=tileset_refs,
            layers=normalized_layers,
            metadata={
                "version": root.attrib.get("version", "1.0"),
                "tiledversion": root.attrib.get("tiledversion", "unknown"),
                "renderorder": root.attrib.get("renderorder", "right-down"),
                "transformations": {
                    "preserved_in_metadata": True,
                    "geometry_uv_transforms_applied": False,
                    "notice": "Stage 03 preserves 32-bit transformation flags (H/V/D) in NormalizedMap; UV and geometry transforms are scheduled for Stage 04 procedural synthesis."
                }
            }
        )

    @classmethod
    def _decode_encoded_data(cls, text: str, encoding: Optional[str], compression: Optional[str]) -> List[int]:
        """Decodes base64-encoded raw tile bytes with optional zlib/gzip decompression."""
        if encoding != "base64":
            raise ValueError(f"Unsupported encoding '{encoding}'")

        decoded_bytes = base64.b64decode(text.encode("ascii"))
        if compression == "zlib":
            decoded_bytes = zlib.decompress(decoded_bytes)
        elif compression == "gzip":
            decoded_bytes = gzip.decompress(decoded_bytes)
        elif compression is not None:
            raise ValueError(f"Unsupported compression '{compression}'")

        # Tile GIDs are stored as 32-bit unsigned little-endian integers (4 bytes per tile)
        tile_count = len(decoded_bytes) // 4
        import struct
        return list(struct.unpack(f"<{tile_count}I", decoded_bytes))

    @classmethod
    def _build_cells_and_grid(
        cls,
        raw_data: List[int],
        width: int,
        height: int,
        tilesets: List[NormalizedTilesetRef]
    ) -> Tuple[List[NormalizedTileCell], List[List[int]]]:
        """Constructs spatial NormalizedTileCell list and 2D grid matrix."""
        cells: List[NormalizedTileCell] = []
        grid: List[List[int]] = [[0 for _ in range(width)] for _ in range(height)]

        for idx, raw_gid in enumerate(raw_data):
            if not isinstance(raw_gid, int) or raw_gid < 0:
                raise ValueError(f"Invalid tile reference: GID must be a non-negative integer, got {raw_gid}")

            x = idx % width
            y = idx // width

            clean_gid, flipped_h, flipped_v, flipped_d = cls.decode_gid(raw_gid)
            local_id, ts_name = cls.resolve_tileset_for_gid(clean_gid, tilesets)
            is_empty = (clean_gid == 0)

            grid[y][x] = clean_gid

            cells.append(NormalizedTileCell(
                x=x,
                y=y,
                raw_gid=raw_gid,
                clean_gid=clean_gid,
                local_tile_id=local_id,
                tileset_name=ts_name,
                flipped_h=flipped_h,
                flipped_v=flipped_v,
                flipped_d=flipped_d,
                is_empty=is_empty,
                is_collidable=not is_empty
            ))

        return cells, grid
