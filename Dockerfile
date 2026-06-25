FROM ubuntu:22.04

LABEL maintainer="Henrique Faria Cordeiro <hcordeiro.loc@gmail.com>"

## Non-interactive apt
ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Etc/UTC

## Install build dependencies, including SSL certificates for Git HTTPS
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ca-certificates \
        git \
        make \
        cmake \
        ninja-build \
        perl \
        gfortran \
        # MPI dependencies
        openmpi-bin \
        libopenmpi-dev \
        mpi-default-dev \
        # NetCDF dependencies
        libnetcdf-dev \
        libnetcdff-dev \
        libhdf5-dev \
        libcurl4-openssl-dev \
        zlib1g-dev && \
    #cleanup
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

## Symlink MPI headers to standard path
RUN ln -s /usr/lib/x86_64-linux-gnu/openmpi/include/mpif* /usr/include/

## Environment variables
ENV MPI_HOME=/usr/lib/x86_64-linux-gnu/openmpi \
    NETCDF_DIR=/usr \
    OMPI_MCA_btl_vader_single_copy_mechanism=none \
    PATH=${MPI_HOME}/bin:$PATH \
    LD_LIBRARY_PATH=${MPI_HOME}/lib:/usr/lib/x86_64-linux-gnu/hdf5/openmpi:$LD_LIBRARY_PATH

## Prepare source directory
WORKDIR /opt
RUN git clone https://gitlab.tudelft.nl/citg/wavemodels/swan.git


WORKDIR /opt/swan

## Lock to latest tested commit
# RUN git checkout 8e819946613f544ddfa7b4a144b3ee090a4cc20e 

## Configure and build with MPI and netCDF support
RUN mkdir build && cd build && \
    cmake .. \
      -G Ninja \
      -DCMAKE_Fortran_COMPILER=mpifort \
      -DMPI=ON \
      -DNETCDF=ON \
      -DCMAKE_Fortran_FLAGS="-I/usr/lib/x86_64-linux-gnu/openmpi/include -fallow-argument-mismatch" && \
    cmake --build . && \
    cmake --install .

## Add SWAN binaries to PATH
ENV PATH="/usr/local/swan/bin:${PATH}"

## Default working directory for runs
WORKDIR /data

## Default Serial run
ENTRYPOINT ["mpirun", "--allow-run-as-root"]
CMD ["-np", "1", "swan.exe", "--help"]

