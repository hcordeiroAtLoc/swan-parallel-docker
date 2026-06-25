#!/usr/bin/env python3
import json
import shutil
import subprocess
from pathlib import Path
import sys

# =========================
# CONFIG 
# =========================
DEFAULT_NP = 8
DEFAULT_DOCKER_IMAGE = "swan-latest"

HOTSTART_RANGE = range(1, DEFAULT_NP+1)
DIRNAME_PARTS = 2             # expected parts in "<year>_<kind>"

# =========================
# UTILS
# =========================
def die(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)

def load_progress(progress_file: Path):
    if progress_file.exists() and progress_file.stat().st_size > 0:
        return json.loads(progress_file.read_text())
    return {}

def save_progress(progress_file: Path, progress: dict):
    progress_file.write_text(json.dumps(progress, indent=2))

def build_docker_cmd(np: int, docker_image: str):
    return [
        "docker", "run", "--rm",
        "-v", "{pwd}:/data",
        docker_image,
        "-np", str(np),
        "swan.exe", "INPUT",
    ]

def run_swan(run_dir: Path, docker_cmd):
    print(f"Running SWAN in {run_dir}")
    cmd = [c.format(pwd=str(run_dir)) for c in docker_cmd]
    subprocess.run(cmd, cwd=run_dir, check=True)

def copy_hotstarts(src_dir: Path, dst_dir: Path, pattern: str):
    for i in HOTSTART_RANGE:
        fname = pattern.format(n=i)
        src = src_dir / fname
        destination = dst_dir / fname
        if not src.exists():
            die(f"Missing hotstart file: {src}")
        shutil.copy2(src, destination)

def discover_years(base_dir: Path):
    years = set()
    for d in base_dir.iterdir():
        if not d.is_dir():
            continue

        parts = d.name.split("_")
        if len(parts) != DIRNAME_PARTS:
            continue

        year, kind = parts
        if year.isdigit() and kind in {"nester", "nested"}:
            years.add(int(year))

    return sorted(years)

def validate_run_dir(base_dir: Path, year: int):
    for suffix in ("nester", "nested"):
        run_dir = base_dir / f"{year}_{suffix}"
        if not run_dir.exists():
            die(f"Required directory missing: {run_dir}")
        if not (run_dir / "INPUT").exists():
            die(f"Missing INPUT file in {run_dir}")

# =========================
# MAIN
# =========================
def main(start_year: int, base_dir: Path, np: int, docker_image: str):
    base_dir = base_dir.expanduser().resolve()
    progress_file = base_dir / "swan_progress.json"
    docker_cmd = build_docker_cmd(np, docker_image)

    years = discover_years(base_dir)
    if start_year not in years:
        die(f"start_year {start_year} not found in directory structure")

    years = [y for y in years if y >= start_year]
    progress = load_progress(progress_file)

    for year in years:
        validate_run_dir(base_dir, year)
        ykey = str(year)
        progress.setdefault(ykey, {})

        nester_dir = base_dir / f"{year}_nester"
        nested_dir = base_dir / f"{year}_nested"

        # -----------------
        # NESTER
        # -----------------
        if progress[ykey].get("nester") != "done":
            print(f"\n=== {year} | NESTER ===")

            if year > start_year:
                prev = base_dir / f"{year-1}_nester"
                copy_hotstarts(
                    prev,
                    nester_dir,
                    pattern=f"{year-1}_nester_hotstart-{{n:03d}}",
                )

            run_swan(nester_dir, docker_cmd)
            progress[ykey]["nester"] = "done"
            save_progress(progress_file, progress)

        # -----------------
        # NESTED
        # -----------------
        if progress[ykey].get("nested") != "done":
            print(f"\n=== {year} | NESTED ===")

            nest_file = nester_dir / f"{year}_output_shallow_nest.nst"
            if not nest_file.exists():
                die(f"Missing nesting file: {nest_file}")

            shutil.copy2(nest_file, nested_dir / nest_file.name)

            if year > start_year:
                prev = base_dir / f"{year-1}_nested"
                copy_hotstarts(
                    prev,
                    nested_dir,
                    pattern=f"{year-1}_nested_hotstart-{{n:03d}}",
                )

            run_swan(nested_dir, docker_cmd)
            progress[ykey]["nested"] = "done"
            save_progress(progress_file, progress)

        print(f"Year {year} completed")

    print("All requested simulations finished")

# =========================
# ENTRY POINT
# =========================
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Run yearly SWAN Nester/Nested simulations"
    )
    parser.add_argument(
        "start_year",
        type=int,
        help="First year to run (must NOT require hotstart files)",
    )
    parser.add_argument(
        "base_dir",
        type=Path,
        help="Base directory containing <year>_nester and <year>_nested runs",
    )
    parser.add_argument(
        "--np",
        type=int,
        default=DEFAULT_NP,
        help=f"Number of processors to use in SWAN (-np). Default: {DEFAULT_NP}",
    )
    parser.add_argument(
        "--docker-image",
        default=DEFAULT_DOCKER_IMAGE,
        help="Docker image name used to run SWAN",
    )

    args = parser.parse_args()
    main(
        args.start_year,
        args.base_dir,
        args.np,
        args.docker_image,
    )
