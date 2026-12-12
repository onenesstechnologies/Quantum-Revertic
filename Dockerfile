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

WORKDIR /build
COPY rust/qrkernel/Cargo.toml rust/qrkernel/Cargo.toml
COPY rust/qrkernel/src rust/qrkernel/src

# The kernel has no external dependencies, so the build needs no network.
RUN cd qrkernel \
    && cargo build --release --offline \
    && cargo test --release --offline \
    && mkdir -p /out \
    && cp target/release/libqrkernel.so /out/ 2>/dev/null || true \
    && cp target/release/qrkernel.so /out/ 2>/dev/null || true \
    && cp target/release/libqrkernel.dylib /out/ 2>/dev/null || true \
    && cp target/release/qrkernel.dll /out/ 2>/dev/null || true

# ---------------------------------------------------------------------------
# Stage 2: the Python runtime
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS runtime

LABEL org.opencontainers.image.title="Quantum Revertic V-Qubits"
LABEL org.opencontainers.image.description="Agent-managed virtual qubits, reversible execution, symbolic proofs and the Quantum Revertic MCP server."
LABEL org.opencontainers.image.licenses="MIT"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    VQUBIT_STORAGE_ROOT=/storage \
    PORT=8000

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
    CMD python -c "import urllib.request,sys; \
sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"

CMD ["python", "-m", "vqubits", "mcp", "--http", "--host", "0.0.0.0", "--port", "8000"]