# The Quantum Revertic deployment image.
#
# The image is built in two stages: the Rust kernel is compiled first, then
# the Python runtime is assembled around it.  The kernel is a plain C-ABI
# shared library, so the builder stage needs only a Rust toolchain -- no
# Python headers and no Python build tooling.
#
# The result is a single image that carries the mathematical runtime, the
# compiled kernel, the MCP server and the research tools.

# ---------------------------------------------------------------------------
# Stage 1: the Rust kernel
# ---------------------------------------------------------------------------
FROM rust:1.99-slim AS kernel

WORKDIR /build/qrkernel
COPY rust/qrkernel/Cargo.toml rust/qrkernel/Cargo.lock ./
COPY rust/qrkernel/src ./src

# The kernel has no external dependencies, so the build needs no network.
#
# The lock file is copied so that the offline build is reproducible, and the
# manifest is copied before the sources so that the dependency layer is
# cached independently of the source changes.
#
# The copy step collects whichever shared library this platform produced.
# It fails the build when no library was produced at all: an earlier version
# of this file hid that failure behind ``|| true``, and the image then
# failed much later, at the ``COPY --from=kernel`` step, with an error that
# pointed at the copy rather than at the build that had actually failed.
RUN cargo build --release --offline \
    && cargo test --release --offline \
    && mkdir -p /out \
    && for lib in target/release/libqrkernel.so target/release/qrkernel.so \
                target/release/libqrkernel.dylib target/release/qrkernel.dll; do \
         if [ -f "$lib" ]; then cp "$lib" /out/; fi; \
       done \
    && test -n "$(ls -A /out)" \
    && ls -l /out

# ---------------------------------------------------------------------------
# Stage 2: the Python runtime
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS runtime

LABEL org.opencontainers.image.title="Quantum Revertic V-Qubits"
LABEL org.opencontainers.image.description="Agent-managed virtual qubits, reversible execution, symbolic proofs and the Quantum Revertic MCP server."
LABEL org.opencontainers.image.licenses="MIT"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    VQUBIT_STORAGE_ROOT=/storage

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY vqubits/ ./vqubits/
COPY examples/ ./examples/
COPY docs/ ./docs/
COPY rust/qrkernel/ ./rust/qrkernel/
COPY --from=kernel /out/ ./vqubits/

# The storage root is a mount point, so an external SSD can be attached
# without rebuilding the image.
RUN mkdir -p /storage && useradd --create-home --uid 10001 vqubits \
    && chown -R vqubits:vqubits /app /storage
USER vqubits

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os,sys,urllib.request; \
    port=os.environ.get('PORT','8000'); \
sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:'+port+'/health', timeout=4).status == 200 else 1)"

# The port is deliberately not passed on the command line: the server falls
# back to the PORT environment variable, which Render sets to 10000 and
# forwards traffic to.  Binding to a fixed 8000 would leave the service
# unreachable behind Render's proxy.
CMD ["python", "-m", "vqubits", "mcp", "--http", "--host", "0.0.0.0"]