"""Build a CDO grid description from the budget grid's lon/lat arrays.

Writes a CF netCDF grid file (centres plus cell corners), and optionally a CDO
text gridfile. Either can be passed to CDO, e.g.

    cdo remapbil,budget_grid.nc era5_fluxes_Wm2.nc era5_on_budget.nc
    cdo remapcon,budget_grid.nc era5_fluxes_Wm2.nc era5_on_budget.nc

remapbil needs only centres; remapcon also needs the corners built here.
Arrays are kept in the budget files' (x, y) order: y varies fastest, which CDO
calls its x direction. Use `to_budget_dims` to rename CDO output back.
"""

import argparse

import numpy as np
import xarray as xrz


def _to_xyz(lon, lat):
    """Unit vectors on the sphere from lon/lat in degrees; last axis is (x, y, z)."""
    lon, lat = np.deg2rad(lon), np.deg2rad(lat)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], axis=-1)


def _to_lonlat(xyz):
    """Lon/lat in degrees from (possibly unnormalised) vectors on the last axis."""
    xyz = xyz / np.linalg.norm(xyz, axis=-1, keepdims=True)
    lon = np.rad2deg(np.arctan2(xyz[..., 1], xyz[..., 0]))
    lat = np.rad2deg(np.arcsin(np.clip(xyz[..., 2], -1.0, 1.0)))
    return lon, lat


def _pad_linear(a):
    """Pad the first two axes by one cell each side, extrapolating linearly."""
    a = np.concatenate([2 * a[:1] - a[1:2], a, 2 * a[-1:] - a[-2:-1]], axis=0)
    return np.concatenate([2 * a[:, :1] - a[:, 1:2], a, 2 * a[:, -1:] - a[:, -2:-1]], axis=1)


def corner_vertices(lon, lat):
    """Cell-corner lon/lat, shape (n + 1, m + 1), for an (n, m) grid of centres.

    Corners are means of the four surrounding centres, taken as 3D vectors so the
    dateline and the pole need no special handling. Edge corners use linearly
    extrapolated centres. This is also the lon_b/lat_b format xESMF expects.
    """
    q = _pad_linear(_to_xyz(lon, lat))
    corners = 0.25 * (q[:-1, :-1] + q[1:, :-1] + q[:-1, 1:] + q[1:, 1:])
    return _to_lonlat(corners)


def cell_bounds(lon_b, lat_b):
    """Four vertices per cell, shape (n, m, 4), ordered anticlockwise as CDO requires."""
    c = _to_xyz(lon_b, lat_b)
    a, b, cc, d = c[:-1, :-1], c[1:, :-1], c[1:, 1:], c[:-1, 1:]
    # Outward normal of the quad: positive means a, b, c, d runs anticlockwise.
    sign = np.einsum("...i,...i", np.cross(b - a, d - a), a)
    if np.all(sign > 0):
        order = (a, b, cc, d)
    elif np.all(sign < 0):
        order = (a, d, cc, b)
    else:
        raise ValueError("cell orientation is mixed; the grid folds or lon/lat are misaligned")
    lon, lat = _to_lonlat(np.stack(order, axis=-2))
    return lon, lat


def grid_dataset(lon, lat):
    """CF grid dataset on dims (x, y) with corner bounds and a dummy variable for CDO."""
    lon_bnds, lat_bnds = cell_bounds(*corner_vertices(lon, lat))
    ds = xrz.Dataset(
        {
            # CDO takes the grid from the first data variable that uses it.
            "mask": (("x", "y"), np.ones(lon.shape, dtype="int8")),
            "lon_bnds": (("x", "y", "nv"), lon_bnds),
            "lat_bnds": (("x", "y", "nv"), lat_bnds),
        },
        coords={
            "lon": (("x", "y"), lon, {"standard_name": "longitude", "units": "degrees_east",
                                      "bounds": "lon_bnds"}),
            "lat": (("x", "y"), lat, {"standard_name": "latitude", "units": "degrees_north",
                                      "bounds": "lat_bnds"}),
        },
    )
    ds["mask"].attrs = {"long_name": "grid placeholder for CDO"}
    return ds


def write_grid_netcdf(lon, lat, path):
    """Write the CF grid file; coordinates and bounds carry no fill value, per CF."""
    ds = grid_dataset(lon, lat)
    encoding = {v: {"_FillValue": None} for v in ("lon", "lat", "lon_bnds", "lat_bnds")}
    ds.to_netcdf(path, encoding=encoding)


def write_cdo_gridfile(lon, lat, path):
    """Write a CDO text grid description; values run with y fastest, as in the budget files."""
    lon_bnds, lat_bnds = cell_bounds(*corner_vertices(lon, lat))
    n, m = lon.shape

    def block(key, values, per_line=8):
        text = [f"{v:.6f}" for v in values]
        body = "\n".join("  ".join(text[i:i + per_line]) for i in range(0, len(text), per_line))
        return f"{key} =\n{body}\n"

    with open(path, "w") as f:
        f.write(
            "gridtype  = curvilinear\n"
            f"gridsize  = {n * m}\n"
            f"xsize     = {m}\n"
            f"ysize     = {n}\n"
            'xname     = lon\nxunits    = "degrees_east"\n'
            'yname     = lat\nyunits    = "degrees_north"\n'
            "nvertex   = 4\n"
        )
        f.write(block("xvals", lon.ravel()))
        f.write(block("xbounds", lon_bnds.ravel()))
        f.write(block("yvals", lat.ravel()))
        f.write(block("ybounds", lat_bnds.ravel()))


def to_budget_dims(ds):
    """Rename the horizontal dims of CDO output, by position, to the budget's (x, y)."""
    slow, fast = ds["lon"].dims
    ds = ds.rename({slow: "_slow", fast: "_fast"})
    return ds.rename({"_slow": "x", "_fast": "y"})


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("npz", help="grid .npz with 2D lon and lat arrays")
    parser.add_argument("--lon-key", default="lons", help="longitude key in the .npz")
    parser.add_argument("--lat-key", default="lats", help="latitude key in the .npz")
    parser.add_argument("--out-nc", default="budget_grid.nc", help="CF netCDF grid file")
    parser.add_argument("--out-txt", default=None, help="optional CDO text gridfile")
    args = parser.parse_args()

    grid = np.load(args.npz)
    lon, lat = grid[args.lon_key].astype("float64"), grid[args.lat_key].astype("float64")
    write_grid_netcdf(lon, lat, args.out_nc)
    if args.out_txt:
        write_cdo_gridfile(lon, lat, args.out_txt)


if __name__ == "__main__":
    main()