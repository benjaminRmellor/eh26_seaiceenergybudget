"""Window-mean ERA5 surface energy fluxes from the ARCO-ERA5 Zarr store.

Averages hourly fluxes over the exact budget intervals (e.g. 15 Nov to 16 Dec)
rather than calendar months. Fluxes are positive downwards (ECMWF convention),
so q_atm = ssr + str + sshf + slhf reproduces Pollock et al. (2026) Eq. 2.

The store holds one hour of the whole globe per chunk, so each hour read costs
a global field whatever the spatial subset. Time one window before running all.
"""

import argparse
import re
from pathlib import Path

import fsspec
import pandas as pd
import xarray as xrz
from dask.diagnostics import ProgressBar

# Version 3 of the ARCO store, which carries the surface fluxes (the v2 store
# used in the hackathon example does not). Anonymous HTTPS access, as for v2.
STORE = (
    "https://storage.googleapis.com/gcp-public-data-arco-era5/ar/"
    "full_37-1h-0p25deg-chunk-1.zarr-v3"
)

# Store name -> short name. The Google ARCO store carries mean rates (W m-2);
# CDS-style stores carry hourly accumulations (J m-2). Both cover the hour
# ending at the time stamp and are positive downwards.
MEAN_RATES = {
    "mean_surface_downward_short_wave_radiation_flux": "ssrd",
    "mean_surface_net_short_wave_radiation_flux": "ssr",
    "mean_surface_downward_long_wave_radiation_flux": "strd",
    "mean_surface_net_long_wave_radiation_flux": "str",
    "mean_surface_sensible_heat_flux": "sshf",
    "mean_surface_latent_heat_flux": "slhf",
}
ACCUMULATIONS = {
    "surface_solar_radiation_downwards": "ssrd",
    "surface_net_solar_radiation": "ssr",
    "surface_thermal_radiation_downwards": "strd",
    "surface_net_thermal_radiation": "str",
    "surface_sensible_heat_flux": "sshf",
    "surface_latent_heat_flux": "slhf",
}
FLUXES = MEAN_RATES
UPWARD = ("sw_up", "lw_up")

# Factor to W m-2: mean rates need none; hourly accumulations divide by 3600 s.
TO_W_M2 = {"mean_rates": 1.0, "accumulations": 1.0 / 3600.0}

# One global 0.25° float32 field: 721 × 1440 × 4 bytes.
GLOBAL_FIELD_BYTES = 721 * 1440 * 4

BUDGET_PATTERN = re.compile(r"budfields_(\d{8})--(\d{8})\.nc$")


def open_arctic(store=STORE, south=40.0):
    """Open the store lazily and keep the six fluxes north of `south` (°N).

    Uses mean rates if the store has them, else hourly accumulations. The
    factor to W m-2 is kept in the `to_w_m2` attribute.
    """
    # chunks=None keeps arrays lazily indexed without dask. chunks={} would build
    # a dask graph over every hourly chunk of all 273 variables, which exhausts RAM.
    era5 = xrz.open_zarr(fsspec.get_mapper(store), consolidated=True, chunks=None)
    for kind, names in (("mean_rates", MEAN_RATES), ("accumulations", ACCUMULATIONS)):
        if all(v in era5 for v in names):
            break
    else:
        keys = ("radiation", "heat_flux", "short_wave", "long_wave")
        candidates = [v for v in era5.data_vars if any(k in v for k in keys)]
        raise KeyError(f"neither flux set is complete; candidates: {candidates}")
    # ERA5 latitude runs north to south.
    ds = era5[list(names)].rename(names).sel(latitude=slice(90, south))
    ds.attrs = {"flux_kind": kind, "to_w_m2": TO_W_M2[kind]}
    return ds


def budget_windows(budget_dir):
    """Return (start, end) Timestamps parsed from budfields_YYYYMMDD--YYYYMMDD.nc names."""
    names = sorted(p.name for p in Path(budget_dir).iterdir() if BUDGET_PATTERN.search(p.name))
    return [
        tuple(pd.to_datetime(BUDGET_PATTERN.search(n).groups(), format="%Y%m%d"))
        for n in names
    ]


def window_mean(era5, start, end, stride=1):
    """Mean surface fluxes over [start, end) in W m-2.

    Parameters
    ----------
    era5 : xrz.Dataset
        Hourly fluxes from `open_arctic`, with the `to_w_m2` attribute.
    start, end : pandas.Timestamp
        Window bounds, as in the budget filenames.
    stride : int
        Keep every `stride`-th hour. Use a divisor of 24 so each hour of day is
        sampled equally; 6 h still integrates the first three diurnal harmonics.

    Returns
    -------
    xrz.Dataset
        ssrd, ssr, strd, str, sshf, slhf and q_atm, positive downwards;
        sw_up and lw_up, positive upwards. One time step at the window centre.
    """
    # The value stamped t covers (t − 1 h, t], so [start, end) is the stamps
    # start + 1 h to end inclusive. Read the factor before the mean drops attrs.
    to_w_m2 = era5.attrs.get("to_w_m2", 1.0)
    hours = era5.sel(time=slice(start + pd.Timedelta(hours=1), end))
    hours = hours.isel(time=slice(None, None, stride))
    # Dask only on the subset: a few hundred tasks, ~30 MB per chunk per variable.
    ds = hours.chunk({"time": 24}).mean("time") * to_w_m2

    ds["sw_up"] = ds["ssrd"] - ds["ssr"]
    ds["lw_up"] = ds["strd"] - ds["str"]
    ds["q_atm"] = ds["ssr"] + ds["str"] + ds["sshf"] + ds["slhf"]
    for name in ds.data_vars:
        ds[name].attrs = {"units": "W m-2", "positive": "up" if name in UPWARD else "down"}

    ds = ds.expand_dims(time=[start + (end - start) / 2])
    return ds.assign_coords(time_start=("time", [start]), time_end=("time", [end]))


def transfer_estimate_gb(windows, stride=1):
    """Upper bound on data read, uncompressed: one global field per variable-hour."""
    hours = sum((end - start) / pd.Timedelta(hours=1) for start, end in windows) / stride
    return hours * len(FLUXES) * GLOBAL_FIELD_BYTES / 1e9


def build(era5, windows, outdir, stride=1):
    """Write one netCDF of window-mean fluxes per budget interval; skip existing files."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    paths = []
    for start, end in windows:
        path = outdir / f"era5_fluxes_{start:%Y%m%d}--{end:%Y%m%d}.nc"
        if not path.exists():
            with ProgressBar():
                ds = window_mean(era5, start, end, stride).compute()
            # Zarr encodings (chunks, compressors) do not translate to netCDF.
            for v in ds.variables:
                ds[v].encoding = {}
            ds.to_netcdf(path)
        paths.append(path)
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--budget-dir", required=True, help="directory of budfields_*.nc")
    parser.add_argument("--outdir", default="era5_arco", help="output directory")
    parser.add_argument("--south", type=float, default=40.0, help="southern edge (°N)")
    parser.add_argument("--stride", type=int, default=1, help="keep every n-th hour")
    parser.add_argument("--first", type=int, default=None, help="only the first n windows")
    args = parser.parse_args()

    windows = budget_windows(args.budget_dir)[: args.first]
    print(f"{len(windows)} windows; at most {transfer_estimate_gb(windows, args.stride):,.0f} GB "
          "uncompressed to read")
    build(open_arctic(south=args.south), windows, args.outdir, args.stride)


if __name__ == "__main__":
    main()