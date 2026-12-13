"""Common CLI helpers; no network or writes by default."""
import argparse
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path


def decimal(value, *, positive=False, nonnegative=False):
    try:
        n = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"Invalid number: {value}") from exc
    if not n.is_finite() or (positive and n <= 0) or (nonnegative and n < 0):
        raise ValueError(f"Number outside allowed range: {value}")
    return n


def positive(value):
    try:
        return decimal(value, positive=True)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def nonnegative(value):
    try:
        return decimal(value, nonnegative=True)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def positive_int(value):
    try:
        n = int(value)
        if n <= 0:
            raise ValueError
        return n
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Expected a positive integer") from exc


def emit(data):
    print(json.dumps(data, ensure_ascii=False, indent=2, default=lambda x: str(x) if isinstance(x, Decimal) else str(x), allow_nan=False))


def cli(parser, run):
    args = parser.parse_args()
    try:
        emit(run(args))
    except (ValueError, OSError, ArithmeticError, ImportError) as exc:
        parser.exit(2, f"Error: {exc}\n")


def read_text_limited(path, limit=5_000_000):
    with Path(path).open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"File exceeds {limit} bytes")
    return data.decode("utf-8-sig")


def skills_path(root=None):
    """Resolve resources in a source checkout or an installed wheel."""
    base = Path(root).resolve() if root is not None else Path(__file__).resolve().parents[1]
    if __package__ == "bytutti_design" and (base / "bytutti_assets").is_dir():
        return base / "bytutti_assets"
    if (base / "skills").is_dir():
        return base / "skills"
    if (base / "bytutti_assets").is_dir():
        return base / "bytutti_assets"
    raise ValueError("Skill resources not found in checkout or installed package")
