"""Generate deterministic synthetic hospital CSV datasets in data/synthetic/."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from intelligence.data_generation.generator import (
    export_synthetic_csvs,
    generate_synthetic_hospital_data,
)


def main() -> None:
    out_dir = ROOT_DIR / "data" / "synthetic"
    dataset = generate_synthetic_hospital_data(seed=42)
    export_synthetic_csvs(dataset, out_dir)
    print(f"Synthetic datasets written to {out_dir}")
    print(f"  Departments: {len(dataset.departments)}")
    print(f"  Beds: {len(dataset.beds)}")
    print(f"  Admission records: {len(dataset.admissions)}")
    print(f"  Staff records: {len(dataset.staff)}")
    print(f"  Shift slots: {len(dataset.shifts)}")
    print(f"  Inventory items: {len(dataset.inventory_items)}")
    print(f"  Inventory usage records: {len(dataset.inventory_usage)}")


if __name__ == "__main__":
    main()
