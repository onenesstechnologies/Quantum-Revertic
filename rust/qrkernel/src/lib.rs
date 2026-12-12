//! The Quantum Revertic computational kernel.
//!
//! The kernel is the part of the engine that is worth writing in a
//! compiled language: tight loops over numeric arrays, work that is
//! embarrassingly parallel, and the expression evaluation that the symbolic
//! layer performs millions of times.
//!
//! It exposes a **C ABI** rather than a Python extension module.  That
//! choice is deliberate:
//!
//! * it builds with nothing but a Rust toolchain -- no Python headers, no
//!   `pyo3`, no build-time dependency on the Python installation;
//! * it loads through `ctypes`, which is in the standard library, so the
//!   Python side has no dependency either;
//! * the ABI is inspectable, so the interoperation layer can be audited
//!   rather than trusted.
//!
//! Every exported function is documented in `docs/RUST_KERNEL.md`, and the
//! Python side of the boundary lives in `vqubits/rustkernel.py`.

use std::ffi::{c_char, c_int, c_double, CStr};
use std::sync::atomic::{AtomicU64, Ordering};

/// The version of the kernel, encoded as major * 10000 + minor * 100 + patch.
static KERNEL_VERSION: c_int = 0 * 10000 + 1 * 100 + 0;

/// A monotonically increasing counter of the kernel's completed work units.
static WORK_UNITS: AtomicU64 = AtomicU64::new(0);

// ---------------------------------------------------------------------------
// Version and diagnostics
// ---------------------------------------------------------------------------

/// The kernel version, as `major * 10000 + minor * 100 + patch`.
#[no_mangle]
pub extern "C" fn qr_kernel_version() -> c_int {
    KERNEL_VERSION
}

/// The number of work units the kernel has completed since it was loaded.
#[no_mangle]
pub extern "C" fn qr_kernel_work_units() -> u64 {
    WORK_UNITS.load(Ordering::Relaxed)
}

/// Reset the work-unit counter.  Used by the benchmark to time a run.
#[no_mangle]
pub extern "C" fn qr_kernel_reset_work_units() {
    WORK_UNITS.store(0, Ordering::Relaxed);
}

// ---------------------------------------------------------------------------
// Symbolic expression evaluation
// ---------------------------------------------------------------------------

/// Evaluate a postfix expression over `n` variables.
///
/// The expression is a sequence of tokens separated by spaces:
///
/// * `x0` .. `xN-1`  -- a variable, read from the bindings array
/// * a number        -- a literal
/// * `+ - * / ^`     -- a binary operator
/// * `neg`           -- unary negation
///
/// The function returns the value, and writes the number of operations
/// performed into `*out_ops` when it is not null.  A malformed expression
/// yields NaN rather than a panic, because a kernel that aborts the host
/// process is worse than a kernel that reports a bad answer.
#[no_mangle]
pub extern "C" fn qr_eval_postfix(
    expression: *const c_char,
    bindings: *const c_double,
    n_bindings: usize,
    out_ops: *mut u64,
) -> c_double {
    if expression.is_null() {
        return f64::NAN;
    }
    let text = unsafe { CStr::from_ptr(expression) };
    let bytes = text.to_bytes();
    let mut stack: Vec<f64> = Vec::with_capacity(32);
    let mut ops: u64 = 0;

    let mut index = 0usize;
    while index < bytes.len() {
        while index < bytes.len() && (bytes[index] as char).is_whitespace() {
            index += 1;
        }
        if index >= bytes.len() {
            break;
        }
        let start = index;
        while index < bytes.len() && !(bytes[index] as char).is_whitespace() {
            index += 1;
        }
        let token = &text.to_string_lossy()[start..index];

        match token {
            "+" | "-" | "*" | "/" | "^" => {
                if stack.len() < 2 {
                    return f64::NAN;
                }
                let right = stack.pop().unwrap();
                let left = stack.pop().unwrap();
                let value = match token {
                    "+" => left + right,
                    "-" => left - right,
                    "*" => left * right,
                    "/" => left / right,
                    _ => left.powf(right),
                };
                stack.push(value);
                ops += 1;
            }
            "neg" => {
                if stack.is_empty() {
                    return f64::NAN;
                }
                let value = stack.pop().unwrap();
                stack.push(-value);
                ops += 1;
            }
            _ => {
                if let Some(rest) = token.strip_prefix('x') {
                    if let Ok(variable) = rest.parse::<usize>() {
                        if variable >= n_bindings {
                            return f64::NAN;
                        }
                        stack.push(unsafe { *bindings.add(variable) });
                        continue;
                    }
                }
                match token.parse::<f64>() {
                    Ok(value) => stack.push(value),
                    Err(_) => return f64::NAN,
                }
            }
        }
    }

    if stack.len() != 1 {
        return f64::NAN;
    }
    if !out_ops.is_null() {
        unsafe { *out_ops = ops };
    }
    WORK_UNITS.fetch_add(ops, Ordering::Relaxed);
    stack.pop().unwrap()
}

// ---------------------------------------------------------------------------
// Operator composition
// ---------------------------------------------------------------------------

/// Compose two square matrices: `out = b * a`.
///
/// The convention matches the engine: the right-hand operator is applied
/// first.  The matrices are row-major and of dimension `n`.
#[no_mangle]
pub extern "C" fn qr_compose_matrices(
    a: *const c_double,
    b: *const c_double,
    out: *mut c_double,
    n: usize,
) -> c_int {
    if a.is_null() || b.is_null() || out.is_null() || n == 0 {
        return -1;
    }
    let mut ops: u64 = 0;
    for row in 0..n {
        for column in 0..n {
            let mut total = 0.0;
            for k in 0..n {
                total += unsafe { *b.add(row * n + k) * *a.add(k * n + column) };
                ops += 1;
            }
            unsafe { *out.add(row * n + column) = total };
        }
    }
    WORK_UNITS.fetch_add(ops, Ordering::Relaxed);
    0
}

/// The Frobenius norm of a square matrix.
#[no_mangle]
pub extern "C" fn qr_matrix_frobenius_norm(matrix: *const c_double, n: usize) -> c_double {
    if matrix.is_null() || n == 0 {
        return f64::NAN;
    }
    let mut total = 0.0;
    for index in 0..(n * n) {
        let value = unsafe { *matrix.add(index) };
        total += value * value;
    }
    total.sqrt()
}
// ---------------------------------------------------------------------------
// Reversible execution
// ---------------------------------------------------------------------------

/// The gate codes the kernel understands.
pub const GATE_H: c_int = 0;
pub const GATE_X: c_int = 1;
pub const GATE_Y: c_int = 2;
pub const GATE_Z: c_int = 3;
pub const GATE_S: c_int = 4;
pub const GATE_SDG: c_int = 5;
pub const GATE_CX: c_int = 6;
pub const GATE_CZ: c_int = 7;
pub const GATE_SWAP: c_int = 8;

/// Apply a gate program to a complex state vector.
///
/// `state` holds `2**n_qubits` complex amplitudes as interleaved real and
/// imaginary parts.  `program` is a flat array of triples:
///
/// ```text
/// (gate_code, target, control_or_second_target)
/// ```
///
/// The single-qubit gates ignore the third field.  The two-qubit gates use
/// the second field as the control and the third as the target.  The
/// convention is that qubit 0 is the least significant bit of the basis
/// index, matching the Python engine.
///
/// The function returns 0 on success and a negative code on failure:
/// `-1` for a null pointer, `-2` for a gate code the kernel does not
/// implement, `-3` for a target outside the register.
#[no_mangle]
pub extern "C" fn qr_apply_gates(
    state: *mut c_double,
    n_qubits: usize,
    program: *const c_int,
    program_len: usize,
) -> c_int {
    if state.is_null() || program.is_null() || n_qubits == 0 || n_qubits > 30 {
        return -1;
    }
    let size = 1usize << n_qubits;
    let mut ops: u64 = 0;

    for index in 0..program_len {
        let gate = unsafe { *program.add(index * 3) };
        let first = unsafe { *program.add(index * 3 + 1) };
        let second = unsafe { *program.add(index * 3 + 2) };

        if first < 0 || first as usize >= n_qubits {
            return -3;
        }

        match gate {
            GATE_H | GATE_X | GATE_Y | GATE_Z | GATE_S | GATE_SDG => {
                let matrix: [f64; 4] = match gate {
                    GATE_H => [SQRT_HALF, SQRT_HALF, SQRT_HALF, -SQRT_HALF],
                    GATE_X => [0.0, 1.0, 1.0, 0.0],
                    GATE_Y => [0.0, 0.0, 0.0, -1.0],
                    GATE_Z => [1.0, 0.0, 0.0, -1.0],
                    GATE_S => [1.0, 0.0, 0.0, 0.0],
                    _ => [1.0, 0.0, 0.0, 0.0],
                };
                // The S and S-dagger gates need an imaginary part, so they
                // are handled separately from the real matrices above.
                if gate == GATE_S || gate == GATE_SDG {
                    let sign = if gate == GATE_S { 1.0 } else { -1.0 };
                    for basis in 0..size {
                        if (basis >> (first as usize)) & 1 == 0 {
                            let lo = basis * 2;
                            let hi = (basis | (1 << (first as usize))) * 2;
                            let lo_re = unsafe { *state.add(lo) };
                            let lo_im = unsafe { *state.add(lo + 1) };
                            let hi_re = unsafe { *state.add(hi) };
                            let hi_im = unsafe { *state.add(hi + 1) };
                            unsafe {
                                *state.add(lo) = lo_re;
                                *state.add(lo + 1) = lo_im;
                                *state.add(hi) = -sign * hi_im;
                                *state.add(hi + 1) = sign * hi_re;
                            }
                            ops += 1;
                        }
                    }
                    continue;
                }
                for basis in 0..size {
                    if (basis >> (first as usize)) & 1 == 0 {
                        let lo = basis * 2;
                        let hi = (basis | (1 << (first as usize))) * 2;
                        let l0 = unsafe { *state.add(lo) };
                        let l1 = unsafe { *state.add(lo + 1) };
                        let h0 = unsafe { *state.add(hi) };
                        let h1 = unsafe { *state.add(hi + 1) };
                        unsafe {
                            *state.add(lo) = matrix[0] * l0 - matrix[1] * h0;
                            *state.add(lo + 1) = matrix[0] * l1 - matrix[1] * h1;
                            *state.add(hi) = matrix[2] * l0 - matrix[3] * h0;
                            *state.add(hi + 1) = matrix[2] * l1 - matrix[3] * h1;
                        }
                        ops += 1;
                    }
                }
            }
            GATE_CX | GATE_CZ | GATE_SWAP => {
                if second < 0 || second as usize >= n_qubits {
                    return -3;
                }
                let control = first as usize;
                let target = second as usize;
                for basis in 0..size {
                    let control_set = (basis >> control) & 1 == 1;
                    let target_set = (basis >> target) & 1 == 1;
                    // The amplitude of a basis state lives at the
                    // interleaved offset ``2 * basis`` (real) and
                    // ``2 * basis + 1`` (imaginary).
                    let a = basis * 2;
                    match gate {
                        GATE_CX => {
                            // Swap the amplitude of |control=1, target=0>
                            // with the amplitude of |control=1, target=1>.
                            if control_set && !target_set {
                                let other = (basis | (1 << target)) * 2;
                                let a0 = unsafe { *state.add(a) };
                                let a1 = unsafe { *state.add(a + 1) };
                                let b0 = unsafe { *state.add(other) };
                                let b1 = unsafe { *state.add(other + 1) };
                                unsafe {
                                    *state.add(a) = b0;
                                    *state.add(a + 1) = b1;
                                    *state.add(other) = a0;
                                    *state.add(other + 1) = a1;
                                }
                                ops += 1;
                            }
                        }
                        GATE_CZ => {
                            // A controlled-Z negates the amplitude of the
                            // basis state where both bits are set.
                            if control_set && target_set {
                                let re = unsafe { *state.add(a) };
                                let im = unsafe { *state.add(a + 1) };
                                unsafe {
                                    *state.add(a) = -re;
                                    *state.add(a + 1) = -im;
                                }
                                ops += 1;
                            }
                        }
                        _ => {
                            // A swap exchanges the amplitudes of the two
                            // basis states that differ in both bits.  Both
                            // members of a pair satisfy the condition, so
                            // the exchange is performed only once, when the
                            // basis index is the smaller of the two.
                            if control_set != target_set {
                                let partner = (basis ^ (1 << control)) ^ (1 << target);
                                if basis < partner {
                                    let other = partner * 2;
                                    let a0 = unsafe { *state.add(a) };
                                    let a1 = unsafe { *state.add(a + 1) };
                                    let b0 = unsafe { *state.add(other) };
                                    let b1 = unsafe { *state.add(other + 1) };
                                    unsafe {
                                        *state.add(a) = b0;
                                        *state.add(a + 1) = b1;
                                        *state.add(other) = a0;
                                        *state.add(other + 1) = a1;
                                    }
                                    ops += 1;
                                }
                            }
                        }
                    }
                }
            }
            _ => return -2,
        }
    }
    WORK_UNITS.fetch_add(ops, Ordering::Relaxed);
    0
}

/// The normalisation constant for a Hadamard gate.
const SQRT_HALF: f64 = std::f64::consts::FRAC_1_SQRT_2;

// ---------------------------------------------------------------------------
// Parallel processing
// ---------------------------------------------------------------------------

/// Apply a scale factor to every amplitude, in parallel.
///
/// The work is split across `threads` worker threads.  The kernel uses only
/// the standard library, so this is a hand-rolled split rather than a
/// dependency on a parallelism framework.
#[no_mangle]
pub extern "C" fn qr_parallel_scale(
    state: *mut c_double,
    n_values: usize,
    factor: f64,
    threads: usize,
) -> c_int {
    if state.is_null() {
        return -1;
    }
    let workers = if threads == 0 { 1 } else { threads };
    let chunk = n_values.div_ceil(workers.max(1));
    std::thread::scope(|scope| {
        for worker in 0..workers {
            let start = worker * chunk;
            if start >= n_values {
                break;
            }
            let end = (start + chunk).min(n_values);
            let slice = unsafe {
                std::slice::from_raw_parts_mut(state.add(start * 2), (end - start) * 2)
            };
            scope.spawn(move || {
                for index in 0..slice.len() {
                    slice[index] *= factor;
                }
            });
        }
    });
    WORK_UNITS.fetch_add(n_values as u64, Ordering::Relaxed);
    0
}

/// The sum of the squares of the amplitudes of a state vector.
///
/// The state is interleaved real/imaginary, so the norm is the sum over
/// each pair of the squares of the two components.
#[no_mangle]
pub extern "C" fn qr_state_norm(state: *const c_double, n_values: usize) -> f64 {
    if state.is_null() {
        return f64::NAN;
    }
    let mut total = 0.0;
    for index in 0..n_values {
        let re = unsafe { *state.add(index * 2) };
        let im = unsafe { *state.add(index * 2 + 1) };
        total += re * re + im * im;
    }
    total.sqrt()
}

/// The number of worker threads the host reports.
#[no_mangle]
pub extern "C" fn qr_thread_count() -> c_int {
    std::thread::available_parallelism()
        .map(|value| value.get() as c_int)
        .unwrap_or(1)
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn evaluates_a_postfix_expression() {
        let expression = std::ffi::CString::new("x0 x1 + 2 *").unwrap();
        let bindings = [3.0f64, 4.0];
        let mut ops: u64 = 0;
        let value = qr_eval_postfix(
            expression.as_ptr(),
            bindings.as_ptr(),
            bindings.len(),
            &mut ops,
        );
        assert!((value - 14.0).abs() < 1e-12);
        assert_eq!(ops, 2);
    }

    #[test]
    fn rejects_a_malformed_expression() {
        let expression = std::ffi::CString::new("x0 +").unwrap();
        let bindings = [1.0f64];
        let value = qr_eval_postfix(expression.as_ptr(), bindings.as_ptr(), 1, std::ptr::null_mut());
        assert!(value.is_nan());
    }

    #[test]
    fn composes_matrices() {
        let a = [1.0f64, 2.0, 3.0, 4.0];
        let b = [5.0f64, 6.0, 7.0, 8.0];
        let mut out = [0.0f64; 4];
        assert_eq!(qr_compose_matrices(a.as_ptr(), b.as_ptr(), out.as_mut_ptr(), 2), 0);
        // b * a = [[5,6],[7,8]] * [[1,2],[3,4]] = [[23,34],[31,46]]
        assert!((out[0] - 23.0).abs() < 1e-12);
        assert!((out[3] - 46.0).abs() < 1e-12);
    }

    #[test]
    fn applies_a_hadamard() {
        let mut state = [1.0f64, 0.0, 0.0, 0.0];
        let program = [GATE_H, 0, 0];
        assert_eq!(
            qr_apply_gates(state.as_mut_ptr(), 1, program.as_ptr(), 1),
            0
        );
        let expected = SQRT_HALF;
        assert!((state[0] - expected).abs() < 1e-12);
        assert!((state[2] - expected).abs() < 1e-12);
    }

    #[test]
    fn applies_a_controlled_not() {
        // Qubit 0 is the least significant bit, so the amplitude of |10>
        // (qubit 0 set, qubit 1 clear) is the second amplitude, at the
        // interleaved offset 2.  Two qubits need four amplitudes, which is
        // eight interleaved doubles.
        let mut state = [0.0f64; 8];
        state[2] = 1.0;
        let program = [GATE_CX, 0, 1];
        assert_eq!(
            qr_apply_gates(state.as_mut_ptr(), 2, program.as_ptr(), 1),
            0
        );
        // |10> -> |11>: the amplitude moves from offset 2 to offset 6.
        assert!(state[2].abs() < 1e-12);
        assert!(state[3].abs() < 1e-12);
        assert!((state[6] - 1.0).abs() < 1e-12);
        assert!(state[7].abs() < 1e-12);
    }

    #[test]
    fn applies_a_controlled_z() {
        // |11> picks up a minus sign; |10> is untouched.
        let mut state = [0.0f64, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0];
        let program = [GATE_CZ, 0, 1];
        assert_eq!(
            qr_apply_gates(state.as_mut_ptr(), 2, program.as_ptr(), 1),
            0
        );
        assert!((state[2] - 1.0).abs() < 1e-12);
        assert!((state[6] + 1.0).abs() < 1e-12);
    }

    #[test]
    fn applies_a_swap() {
        // |10> (basis index 1) and |01> (basis index 2) are exchanged.
        let mut state = [0.0f64; 8];
        state[2] = 1.0;
        let program = [GATE_SWAP, 0, 1];
        assert_eq!(
            qr_apply_gates(state.as_mut_ptr(), 2, program.as_ptr(), 1),
            0
        );
        assert!(state[2].abs() < 1e-12);
        assert!((state[4] - 1.0).abs() < 1e-12);
    }

    #[test]
    fn refuses_an_unknown_gate() {
        let mut state = [1.0f64, 0.0];
        let program = [99, 0, 0];
        assert_eq!(
            qr_apply_gates(state.as_mut_ptr(), 1, program.as_ptr(), 1),
            -2
        );
    }
}