# SWAN Parallel Docker

![SWAN](https://img.shields.io/badge/SWAN-41.51-green)
![MPI](https://img.shields.io/badge/OpenMPI-enabled-orange)
![NetCDF](https://img.shields.io/badge/NetCDF-enabled-blue)

A Dockerized build of **SWAN 41.51** with **OpenMPI** and **NetCDF** support.

This repository allows users to run serial or parallel SWAN simulations without manually compiling SWAN and its dependencies. The image is built from source and pinned to a specific SWAN commit to improve reproducibility.

## Features

- SWAN 41.51 compiled from source
- OpenMPI support for parallel execution
- NetCDF support enabled
- Reproducible build pinned to a fixed SWAN commit
- Simple volume-based workflow for input/output files
- Helper script for nested simulations

---

# Quick Start

Clone the repository and build the Docker image:

```bash
git clone https://github.com/hcordeiroAtLoc/swan-parallel-docker.git
cd swan-parallel-docker

docker build -t swan4151 .
```

Assuming the working directory contains the run directory, run a mpi-parallel SWAN case with 4 processors:

```bash
docker run --rm \
  -v $(pwd)/runs/case1:/data \
  swan4151 -np 4 swan.exe INPUT
```

All outputs will be written directly to the mounted directory.

---

# Requirements

- Docker Engine
- Sufficient memory and CPU resources for your SWAN simulation

No local SWAN, MPI, NetCDF, or compiler installation is required.

---

# 1 – User Guide

This guide walks you through running the **SWAN** wave model inside a Docker container.


# 1.1 – Building the Docker Image

Navigate to the repository directory:

```bash
cd swan-parallel-docker
```

Build the image:

```bash
docker build -t swan4151 .
```

The first build may take several minutes because SWAN is compiled from source with MPI and NetCDF support.

The tag "swan4151" is merely a suggestion, you can name it as you wish

---

# 1.2 – Running SWAN

**Important:** use absolute paths or `$(pwd)` when mounting directories.

Assume the following directory structure:

```
runs/
└── case1/
    ├── INPUT
    └── bathymetry.bot
```

## 1.2.1 Serial Execution

```bash
docker run --rm \
  -v /home/user/workspace/swan-runs/case1:/data \
  swan4151
```

This uses the default settings:

```
mpirun --allow-run-as-root -np 1 swan.exe --help
```

Output files will appear in:

```
/home/user/workspace/swan-runs/case1
```

---

## 1.2.2 Parallel Execution

To run SWAN using 4 MPI processes:

```bash
docker run --rm \
  -v $(pwd):/data \
  swan4151 -np 4 swan.exe INPUT
```

Notes:

- `$(pwd)` expands to the current directory
- The current directory should contain your SWAN case
- Paths containing spaces or non-ASCII characters have not been tested

---

# 1.3 – What Happens Inside the Container?

The container executes SWAN through OpenMPI.

Example:

```
mpirun --allow-run-as-root -np 4 swan.exe INPUT
```

The mounted directory becomes:

```
/data
```

inside the container and acts as the working directory.

All inputs are read from this location and all outputs are written back to it.

---

# 2. FAQ

### Where do I place my input files?

Create directories for each run under a `runs` directory.

Place your `INPUT` file and any required boundary, bathymetry, or forcing files inside the run directory.

Example:

```
runs/
└── case1/
    ├── INPUT
    ├── bathymetry.bot
    └── waves.bnd
```

Mount the run directory to `/data` inside the container.

SWAN will then find and execute `/data/INPUT`.

---

### Where do outputs go?

All SWAN outputs are written to the working directory, i.e., `/data`, which maps directly to your local run directory.

---

### How do I view logs or errors?

Console output is displayed in your terminal.

For detailed information, inspect SWAN-generated files such as:

```
PRINT
Errfile
```

inside your run directory.

---

### Can I reuse the same container for multiple runs?

Yes.

The image only needs to be built once.

Each `docker run` invocation launches a clean container instance.

You only need to rebuild the image if:

- The Dockerfile changes
- You want to rebuild using a newer source commit

---

### Does this support parallel (MPI) execution?

Yes.

The image includes OpenMPI.

Use:

```
-np <N>
```

to specify the number of MPI processes.

Examples:

```
-np 1
```

Serial execution

```
-np 4
```

4 MPI processes

```
-np 8
```

8 MPI processes

Performance gains depend on your model setup, grid size, and available hardware.

---


# 3 – Best Practices for Project Structure

Recommended structure:

```
project-root/
├── Dockerfile
├── runs/
│   ├── case1/
│   │   ├── INPUT
│   │   ├── bathymetry.bot
│   │   ├── east_waves.bnd
│   │   └── output/
│   ├── case2/
│   └── caseN/
└── scripts/
    ├── run_nested.py
    └── <your helper scripts>
```

---

# 4 – Running Nested Simulations with run_nested.py

Script location:

```
scripts/run_nested.py
```

Directory structure:

```
case_nested/
├── 2015_nester/
│   └── INPUT
├── 2015_nested/
│   └── INPUT
├── 2016_nester/
│   └── INPUT
├── 2016_nested/
│   └── INPUT
...
```

Directory naming convention:

```
<year>_nester
<year>_nested
```

## Usage

```bash
python scripts/run_nested.py <start_year> <base_dir>
```

Example:

```bash
python scripts/run_nested.py 2015 runs/nested_run \
  --np 8 \
  --docker-image swan4151
```

## Workflow

For each year ≥ start_year, the script:

1. Run Nester simulation
2. Copy hotstart files (if applicable)
3. Copy generated `.nst` file
4. Run Nested simulation
5. Save progress in `swan_progress.json`


---

## Restarting Runs

If a long simulation fails midway:

Example:

```
2014 → 2017
```

and only 2016–2017 is broken:

Simply edit:

```
swan_progress.json
```

remove affected years, and rerun the same command.

No need to restart from scratch.

---

# 5 Reproducibility

SWAN is built from a fixed commit:

For a commit-update request, open an issue regarding the subject

```
8e819946613f544ddfa7b4a144b3ee090a4cc20e
```

This ensures consistent builds across time.

---

# 6 Disclaimer

This repository provides Docker tooling only.
This docker was generated as a part of the work in the following article.

*Citation:*

*in-review*

--- 
SWAN is developed by Delft University of Technology and is subject to its original licensing terms.

*Citation*:

Booij, N., R. C. Ris, and L. H. Holthuijsen (1999), A third-generation wave model for coastal regions: 1. Model description and validation, J. Geophys. Res., 104(C4), 7649–7666, doi:10.1029/98JC02622.