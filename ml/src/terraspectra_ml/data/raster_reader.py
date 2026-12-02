from pathlib import Path
import numpy as np


def read_raster(path, bands=None):
    """Read selected raster bands as a float32 (bands, rows, columns) array."""
    try:
        import rasterio
    except ImportError as exc:
        raise RuntimeError("Install rasterio in project environment") from exc

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)

    with rasterio.open(path) as src:
        indexes = list(bands) if bands is not None else list(
            range(1, src.count + 1)
        )
        if not indexes or any(i < 1 or i > src.count for i in indexes):
            raise ValueError("Band indexes are outside the raster band range")

        data = src.read(indexes, masked=True)
        return np.asarray(data.filled(np.nan), dtype=np.float32)


def read_window(path, window, bands=None, return_metadata=False):
    """Read the raster intersection of a window and optionally return metadata."""
    try:
        import rasterio
        from rasterio.windows import Window
    except ImportError as exc:
        raise RuntimeError("Install rasterio in project environment") from exc

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)

    if not isinstance(window, Window):
        raise TypeError("window must be a rasterio Window")

    if window.width <= 0 or window.height <= 0:
        raise ValueError("Window dimensions must be positive")

    with rasterio.open(path) as src:
        indexes = list(bands) if bands is not None else list(
            range(1, src.count + 1)
        )
        if not indexes or any(i < 1 or i > src.count for i in indexes):
            raise ValueError("Band indexes are outside the raster band range")

        raster_extent = Window(0, 0, src.width, src.height)

        try:
            actual_window = window.intersection(raster_extent)
        except rasterio.errors.WindowError as exc:
            raise ValueError("Requested window does not overlap the raster") from exc

        if actual_window.width <= 0 or actual_window.height <= 0:
            raise ValueError("Requested window does not overlap the raster")

        data = src.read(indexes, window=actual_window, masked=True)
        arr = np.asarray(data.filled(np.nan), dtype=np.float32)

        if not return_metadata:
            return arr

        actual_values = {
            "row_off": float(actual_window.row_off),
            "col_off": float(actual_window.col_off),
            "height": float(actual_window.height),
            "width": float(actual_window.width),
        }
        requested_values = {
            "row_off": float(window.row_off),
            "col_off": float(window.col_off),
            "height": float(window.height),
            "width": float(window.width),
        }

        return {
            "image": arr,
            "invalid_mask": ~np.isfinite(arr),
            "transform": src.window_transform(actual_window),
            "crs": src.crs,
            "source": str(path),
            "bands": indexes,
            "wavelengths": None,
            "window": actual_values,
            "requested_window": requested_values,
            "bounds": tuple(
                rasterio.windows.bounds(actual_window, src.transform)
            ),
            "source_dimensions": {
                "width": src.width,
                "height": src.height,
            },
            "is_edge_window": actual_values != requested_values,
        }


def inspect_raster(path):
    """Return raster dimensions, band count and geospatial metadata."""
    try:
        import rasterio
    except ImportError as exc:
        raise RuntimeError("Install rasterio in project environment") from exc

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)

    with rasterio.open(path) as src:
        return {
            "width": src.width,
            "height": src.height,
            "count": src.count,
            "band_count": src.count,
            "dtype": src.dtypes,
            "crs": str(src.crs) if src.crs is not None else None,
            "transform": tuple(src.transform),
            "nodata": src.nodata,
        }
