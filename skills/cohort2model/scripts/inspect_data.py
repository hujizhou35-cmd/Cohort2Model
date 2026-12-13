"""Small-file QC. Use study-specific streaming adapters for large or other formats."""

from __future__ import annotations

import csv
import hashlib
import math
import statistics
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from zipfile import BadZipFile

from common import number, require


def rows(path, sheet=None):
    ext = Path(path).suffix.lower()
    if ext == ".xlsx":
        import openpyxl

        try:
            book = openpyxl.load_workbook(path, read_only=True, data_only=False)
        except BadZipFile as err:
            raise ValueError("unreadable workbook") from err
        try:
            require(sheet or len(book.sheetnames) == 1, "multiple worksheets, choose --sheet")
            for line in book[sheet or book.sheetnames[0]].iter_rows():
                require(
                    not any(cell.data_type in ("f", "e") for cell in line),
                    "workbook contains formulas or errors, verify and export values",
                )
                yield [cell.value for cell in line]
        finally:
            book.close()
        return
    require(ext in (".csv", ".tsv") and sheet is None, "use CSV, TSV or XLSX")
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        try:
            yield from csv.reader(stream, delimiter="\t" if ext == ".tsv" else ",", strict=True)
        except csv.Error as err:
            raise ValueError("invalid delimited file") from err


def read_table(path, sheet=None):
    iterator = rows(path, sheet)
    raw = next(iterator, None)
    require(raw and all(cell is not None for cell in raw), "missing header")
    header = [str(t).strip() for t in raw]
    require(all(header) and len(header) == len(set(header)), "duplicate or empty header")
    for i, row in enumerate(iterator, start=2):
        require(len(row) == len(header), f"row {i} has the wrong width")
        yield dict(zip(header, row))


def embedded_keys(path, source, patient_column, visit_column):
    """Compare every embedded pair. A consistent but wrong patient is still wrong."""
    require(patient_column != visit_column, "patient and visit columns must differ")
    count = 0
    for count, row in enumerate(read_table(path), 1):
        for field, column in (("patient", patient_column), ("visit", visit_column)):
            value = row.get(column)
            require(
                value is not None and str(value) == source[field],
                f"embedded {field} mismatch or missing at record {count}",
            )
    require(count, "empty source file")
    return count


def decimal(value, label):
    try:
        return number(float(value), label)
    except (ValueError, TypeError, OverflowError) as err:
        raise ValueError(f"invalid numeric value for {label}") from err


def summary(items):
    return {
        "min": min(items),
        "median": statistics.median(items),
        "max": max(items),
        "mean": statistics.fmean(items),
        "sd_population": statistics.pstdev(items),
    }


def table(path, identifier=None, sheet=None, missing=()):
    data = list(read_table(path, sheet))
    require(data, "no records")
    absent = {"", *missing}
    cols = {}
    result = {"rows": len(data), "columns": cols}
    require(identifier is None or identifier in data[0], "ID column not found")
    for key in data[0]:
        content = ["" if row[key] is None else str(row[key]).strip() for row in data]
        values = [v for v in content if v not in absent]
        counts = Counter(values)
        kinds = Counter()
        numeric = []
        for value in values:
            try:
                x = float(value)
            except ValueError:
                try:
                    date.fromisoformat(value)
                    kinds["date"] += 1
                except ValueError:
                    try:
                        datetime.fromisoformat(value)
                        kinds["datetime"] += 1
                    except ValueError:
                        kinds["text"] += 1
            else:
                if math.isfinite(x):
                    kinds["numeric"] += 1
                    numeric.append(x)
                else:
                    kinds["nonfinite"] += 1
        cols[key] = {
            "observed_types": dict(kinds),
            "distinct": len(counts),
            "missing": len(data) - len(values),
            "missing_fraction": (len(data) - len(values)) / len(data),
        }
        if key == identifier:
            result["identified_people_or_units"] = len(counts)
            result["units_repeated"] = sum(n > 1 for n in counts.values())
        elif numeric:
            cols[key]["numeric_only"] = summary(numeric)
    return result


def signal_profile(path, time, channel, hz, rails=None):
    number(hz, "sample rate", positive=True)
    data = list(read_table(path))
    require(
        len(data) > 1 and time in data[0] and channel in data[0] and time != channel,
        "missing time, channel or samples",
    )
    times = [decimal(r[time], f"time row {i}") for i, r in enumerate(data, 2)]
    signal = [decimal(r[channel], f"channel row {i}") for i, r in enumerate(data, 2)]
    gaps = [b - a for a, b in zip(times, times[1:])]
    bad = next((i for i, d in enumerate(gaps, 3) if d <= 0), None)
    require(not bad, f"non-increasing time at row {bad}")
    measured = 1 / statistics.median(gaps)
    rail_count = None
    if rails is not None:
        lo, hi = rails
        require(number(lo, "lower rail") < number(hi, "upper rail"), "reversed rails")
        rail_count = sum(v <= lo or v >= hi for v in signal)
    return {
        "samples": len(signal),
        "span_seconds": times[-1] - times[0],
        "declared_hz": hz,
        "median_hz": measured,
        "max_interval": max(gaps),
        "rate_relative_error": abs(measured / hz - 1),
        "gaps_over_1.5_periods": sum(d * hz > 1.5 for d in gaps),
        "rail_hits": rail_count,
        "flat_pairs": sum(a == b for a, b in zip(signal, signal[1:])),
        "channel": channel,
        "amplitude": summary(signal),
    }


def dicom(path):
    import numpy as np
    import pydicom

    try:
        ds = pydicom.dcmread(path)
        pixels = ds.pixel_array
    except Exception as err:
        raise ValueError(
            f"DICOM pixel decode failed ({type(err).__name__}), check transfer syntax and codecs"
        ) from err
    require(pixels.size and np.isfinite(pixels).all(), "empty or nonfinite DICOM pixels")
    expected = int(ds.Rows) * int(ds.Columns) * int(ds.SamplesPerPixel) * int(ds.get("NumberOfFrames", 1))
    require(pixels.size == expected, "decoded pixel count disagrees with frame geometry")

    def array(key):
        return [decimal(x, key) for x in ds.get(key, [])] or None

    def hashed(key):
        return hashlib.sha256(str(ds[key].value).encode()).hexdigest() if key in ds else None

    spacing, axes = array("PixelSpacing"), array("ImageOrientationPatient")
    if spacing:
        require(len(spacing) == 2 and min(spacing) > 0, "invalid pixel spacing")
    if axes:
        require(
            len(axes) == 6
            and np.allclose(
                np.array(axes).reshape(2, 3) @ np.array(axes).reshape(2, 3).T, np.eye(2), atol=1e-3
            ),
            "invalid direction cosines",
        )
    return {
        "shape": list(pixels.shape),
        "dtype": str(pixels.dtype),
        "photometric": str(ds.get("PhotometricInterpretation", "")),
        "spacing_mm": spacing,
        "orientation": axes,
        "position": array("ImagePositionPatient"),
        "time_present": bool(
            ds.get("AcquisitionDateTime") or (ds.get("AcquisitionDate") and ds.get("AcquisitionTime"))
        ),
        "series_hash": hashed("SeriesInstanceUID"),
        "instance_hash": hashed("SOPInstanceUID"),
        "pixels_hash": hashlib.sha256(pixels.tobytes()).hexdigest(),
        "stored_pixels": {
            "min": float(np.min(pixels)),
            "max": float(np.max(pixels)),
            "mean": float(np.mean(pixels)),
            "sd_population": float(np.std(pixels)),
        },
    }
