#!/usr/bin/env python3
"""Generate eval corpus PDFs and ingest via API (both sovereign + naive collections)."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import fitz
import httpx

CORPUS: list[tuple[str, list[str]]] = [
    (
        "manual.pdf",
        [
            "Sample Engineering Manual Rev B",
            "Part number: XK-9001-A",
            "Torque spec: 45 Nm",
            "Error code E-1042 indicates low hydraulic fluid.",
            "Bolt tightening: star pattern from center outward.",
        ],
    ),
    (
        "safety.pdf",
        [
            "Site Safety Procedures",
            "PPE required: safety glasses and steel-toe boots for hydraulic press.",
            "Maximum noise level in production zone: 85 dB.",
            "Fire extinguishers must be inspected monthly.",
            "Approved ambient temperature: 5 C to 40 C.",
            "Lockout-tagout requires approval by site EHS manager.",
        ],
    ),
    (
        "hydraulics.pdf",
        [
            "Hydraulic System Specification",
            "Operating pressure: 210 bar",
            "Hydraulic fluid: ISO VG 46",
            "Pump flow rate at rated speed: 42 L/min",
            "Relief valve set point: 250 bar",
            "Cylinder bore diameter: 80 mm",
        ],
    ),
    (
        "electrical.pdf",
        [
            "Electrical Control Panel Specification",
            "Supply voltage: 480 V AC",
            "Main circuit fuse rating: 32 A",
            "Motor full-load current: 18.5 A",
            "Motor leads wire gauge: 8 AWG",
            "Control circuit voltage: 24 V DC",
        ],
    ),
    (
        "maintenance.pdf",
        [
            "Maintenance Schedule Rev C",
            "Oil filter replacement: every 500 operating hours",
            "Main bearing grease: NLGI 2 lithium complex",
            "Pressure sensor calibration interval: 12 months",
            "Spare parts kit part number: SPK-2200",
        ],
    ),
]


def write_pdf(path: Path, lines: list[str]) -> None:
    doc = fitz.open()
    page = doc.new_page()
    y = 72
    for line in lines:
        page.insert_text((72, y), line, fontsize=11)
        y += 24
    doc.save(path)
    doc.close()


def ingest_pdf(api_url: str, api_key: str, pdf_path: Path) -> str:
    headers = {"X-API-Key": api_key}
    with httpx.Client(timeout=120.0) as client:
        with pdf_path.open("rb") as handle:
            resp = client.post(
                f"{api_url}/ingest",
                files={"file": (pdf_path.name, handle, "application/pdf")},
                headers=headers,
            )
        resp.raise_for_status()
        task_id = resp.json()["task_id"]
        for _ in range(120):
            status = client.get(f"{api_url}/ingest/{task_id}", headers=headers).json()
            if status.get("status") == "completed":
                return task_id
            if status.get("status") == "failed":
                raise RuntimeError(status.get("error", "ingest failed"))
            time.sleep(2)
    raise TimeoutError(f"Ingest timed out for {pdf_path.name}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed eval corpus into sovereign + naive collections")
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--api-key", default="dev-local-key")
    parser.add_argument("--output-dir", default="data/eval_corpus")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for filename, lines in CORPUS:
        pdf_path = out_dir / filename
        write_pdf(pdf_path, lines)
        task_id = ingest_pdf(args.api_url, args.api_key, pdf_path)
        print(f"INGESTED {filename} task_id={task_id}")

    print(f"Seeded {len(CORPUS)} documents into both collections.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
