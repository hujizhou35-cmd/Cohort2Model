"""Generate fictitious patients and raw sensor files. No downloads or patient examples."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

CASES = ("binary", "regression", "survival", "ppg", "imaging", "fusion")
SEED = 74071


def save_json(path, value):
    Path(path).write_text(
        json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def write_csv(path, records):
    with Path(path).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def synthetic_signal(path, pid, visit, z, rng):
    t = np.arange(240) / 40
    phase = (t * (1.3 + 0.18 * np.tanh(z)) + rng.uniform()) % 1
    pulse = np.exp(-(((phase - 0.26) / 0.12) ** 2)) + 0.27 * np.exp(-(((phase - 0.53) / 0.15) ** 2))
    samples = (1 + 0.35 * np.tanh(z)) * pulse + rng.normal(0, 0.04, len(t))
    write_csv(
        path,
        [dict(second=f"{s:.7f}", ppg=f"{x:.7f}", participant=pid, visit=visit) for s, x in zip(t, samples)],
    )


def synthetic_image(path, pid, visit, z, rng):
    import pydicom
    from pydicom.dataset import FileDataset, FileMetaDataset
    from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid

    def uid(label):
        return generate_uid(entropy_srcs=["Cohort2Model-fiction", pid, label])

    meta = FileMetaDataset()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID = uid("image")
    ds = FileDataset(str(path), {}, file_meta=meta, preamble=b"\x00" * 128)
    ds.SOPClassUID, ds.SOPInstanceUID = meta.MediaStorageSOPClassUID, meta.MediaStorageSOPInstanceUID
    ds.StudyInstanceUID, ds.SeriesInstanceUID = uid("study"), uid("series")
    ds.Modality, ds.ConversionType = "OT", "SYN"
    ds.PatientID, ds.StudyID = pid, visit
    ds.PatientName = "Fiction^Only"
    ds.AcquisitionDate, ds.AcquisitionTime = "20000101", "115950"
    ds.Rows = ds.Columns = 32
    ds.SamplesPerPixel, ds.PhotometricInterpretation = 1, "MONOCHROME2"
    ds.PixelSpacing = [0.7, 0.7]
    ds.ImagePositionPatient = [0, 0, 0]
    ds.ImageOrientationPatient = [1, 0, 0, 0, 1, 0]
    ds.BitsAllocated = ds.BitsStored = 16
    ds.HighBit, ds.PixelRepresentation = 15, 0
    y, x = np.mgrid[-16:16, -16:16]
    blob = np.exp(-(x**2 + y**2) / 58)
    pixels = 240 + (310 + 125 * np.tanh(z)) * blob + rng.normal(0, 24, blob.shape)
    ds.PixelData = np.round(pixels).astype("<u2").tobytes()
    pydicom.dcmwrite(path, ds, enforce_file_format=True)


def generate(case, raw, n=120):
    """Each synthetic data source varies independently of row order and file names."""
    raw = Path(raw)
    raw.mkdir(parents=True, exist_ok=False)
    seed = SEED + CASES.index(case)
    rng = np.random.default_rng(seed)
    patients = []
    sources = []
    for i in range(n):
        pid, visit, key = f"P{i:04}", f"V{i:04}", f"O{i:04}"
        age = int(rng.integers(22, 84))
        v, signal = rng.normal(size=2)
        risk = (age - 55) / 36 + 0.8 * v
        if case in ("ppg", "imaging", "fusion"):
            risk += signal
        row = {
            "id": key,
            "patient": pid,
            "visit": visit,
            "cutoff": 0,
            "age": age,
            "marker": "" if i % 9 == 4 else round(90 + v * 12, 3),
            "marker_ready": -60,
            "later_result": round(5 + risk + rng.normal(), 3),
            "later_ready": 7200,
        }
        if case == "regression":
            row.update(pressure=round(119 + 8 * risk + rng.normal(0, 8), 3) if i else 211.0, unit="mmHg")
        elif case == "survival":
            failure = int(rng.exponential(450 * np.exp(-risk))) + 1
            last_contact = min(int(rng.integers(60, 620)), 365)
            row.update(
                days=min(failure, last_contact),
                event=int(failure <= last_contact),
                event_date_day=failure if failure <= last_contact else "",
                last_contact=last_contact,
            )
        else:
            row.update(event_30d=int(rng.uniform() < 1 / (1 + np.exp(0.25 - risk))))
        patients.append(row)
        if case not in ("ppg", "imaging", "fusion") or (case != "ppg" and i % 5 == 1):
            continue
        record = dict(id=key, patient=pid, visit=visit, end=-10, available=-5)
        if case == "imaging":
            record.update(start=-10, file=f"{key}.dcm")
            synthetic_image(raw / record["file"], pid, visit, signal, rng)
        else:
            record.update(start=-16, file=f"{key}.csv", hz=40)
            synthetic_signal(raw / record["file"], pid, visit, signal, rng)
        sources.append(record)
    write_csv(raw / "cohort.csv", patients)
    if sources:
        save_json(raw / "sources.json", sources)
    order = np.random.default_rng(seed + 300).permutation([p["patient"] for p in patients])
    save_json(
        raw / "groups.json", {str(p): ("train" if j < n * 0.7 else "evaluate") for j, p in enumerate(order)}
    )
    save_json(raw / "origin.json", {"seed": seed, "fictional": True, "case": case, "n": n})
