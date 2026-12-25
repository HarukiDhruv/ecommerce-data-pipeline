import csv
import json
import math
from collections.abc import Iterator
from pathlib import Path

from .config import COLUMNS, JSON_TABLES


def _reject_constant(token: str) -> None:
    raise ValueError(f"Invalid JSON constant: {token}")


def _finite_float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise ValueError("JSON number exceeds finite float range")
    return value


def records(folder: Path, table: str) -> Iterator[tuple[dict, str]]:
    suffix = "jsonl" if table in JSON_TABLES else "csv"
    with (folder / f"{table}.{suffix}").open(encoding="utf-8-sig", newline="") as file:
        if table in JSON_TABLES:
            for line in file:
                try:
                    row = json.loads(line, parse_constant=_reject_constant,
                                     parse_float=_finite_float)
                    if not isinstance(row, dict):
                        raise ValueError("Expected JSON object")
                    yield row, ""
                except ValueError as exc:
                    yield {"raw": line.rstrip()}, str(exc)
        else:
            reader = csv.DictReader(file, strict=True)
            if reader.fieldnames != COLUMNS[table]:
                raise ValueError(f"{table}: unexpected CSV header")
            for row in reader:
                yield row, ""
