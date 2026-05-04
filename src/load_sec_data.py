from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from src.config import REQUIRED_NUM_COLUMNS, REQUIRED_SUB_COLUMNS


def _read_sec_text(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, sep="\t", dtype=str, low_memory=False)


def _read_from_zip(zip_path: Path, member_name: str) -> pd.DataFrame | None:
    with ZipFile(zip_path) as zf:
        matches = [name for name in zf.namelist() if name.endswith(member_name)]
        if not matches:
            return None
        with zf.open(matches[0]) as handle:
            return pd.read_csv(handle, sep="\t", dtype=str, low_memory=False)


def discover_sec_frames(sec_dir: Path) -> list[tuple[pd.DataFrame, pd.DataFrame]]:
    """Find SEC Financial Statement Data Set sub.txt and num.txt files in folders or ZIPs."""
    if not sec_dir.exists():
        raise FileNotFoundError(f"SEC directory not found at {sec_dir}")

    frames: list[tuple[pd.DataFrame, pd.DataFrame]] = []
    for sub_path in sorted(sec_dir.rglob("sub.txt")):
        num_path = sub_path.with_name("num.txt")
        if num_path.exists():
            frames.append((_read_sec_text(sub_path), _read_sec_text(num_path)))

    for zip_path in sorted(sec_dir.rglob("*.zip")):
        sub = _read_from_zip(zip_path, "sub.txt")
        num = _read_from_zip(zip_path, "num.txt")
        if sub is not None and num is not None:
            frames.append((sub, num))
    return frames


def read_sec_data(sec_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    frames = discover_sec_frames(sec_dir)
    if not frames:
        raise FileNotFoundError(
            f"No SEC sub.txt/num.txt pairs found under {sec_dir}. Use --sample or place SEC files there."
        )
    sub = pd.concat([item[0] for item in frames], ignore_index=True)
    num = pd.concat([item[1] for item in frames], ignore_index=True)

    missing_sub = REQUIRED_SUB_COLUMNS - set(sub.columns)
    missing_num = REQUIRED_NUM_COLUMNS - set(num.columns)
    if missing_sub:
        raise ValueError(f"SEC sub.txt files are missing columns: {sorted(missing_sub)}")
    if missing_num:
        raise ValueError(f"SEC num.txt files are missing columns: {sorted(missing_num)}")

    sub["cik"] = pd.to_numeric(sub["cik"], errors="coerce").astype("Int64")
    sub["fy"] = pd.to_numeric(sub["fy"], errors="coerce").astype("Int64")
    sub["period"] = pd.to_datetime(sub["period"], format="%Y%m%d", errors="coerce")
    sub["filed"] = pd.to_datetime(sub["filed"], format="%Y%m%d", errors="coerce")

    num["value"] = pd.to_numeric(num["value"], errors="coerce")
    num["fy"] = pd.to_numeric(num["fy"], errors="coerce").astype("Int64")
    num["qtrs"] = pd.to_numeric(num["qtrs"], errors="coerce").astype("Int64")
    num["ddate"] = pd.to_datetime(num["ddate"], format="%Y%m%d", errors="coerce")
    num["filed"] = pd.to_datetime(num["filed"], format="%Y%m%d", errors="coerce")
    return sub, num

