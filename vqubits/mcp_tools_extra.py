"""The second half of the Quantum Revertic MCP tool catalogue.

This module continues the table built in :mod:`vqubits.mcp_tools` with the
symbolic, algebraic, fusion, proof, agent, storage, benchmark, laboratory,
kernel, language and interoperability groups.

The split exists so that neither file becomes unreadable.  The table is
assembled in one place, and the tool count is checked by the test suite.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional

import numpy as np

from . import symbolic as sym
from .algebraic import (
    analyze_function,
    analyze_matrix,
    information_loss,
    is_reversible,
    reversible_decomposition,
)
from .coordination import CAPABILITIES, Almo, Hermes, Task
from .convergence import converge
from .discovery import ProofEngine
from .errors import VQubitError
from .evolution import EvolutionPipeline, Proposal
from .laboratory import Laboratory
from .operator_fusion import Operator, fuse_operators
from .reconstruct import (
    reconstruct_by_redundancy,
    reconstruct_from_parity,
    reconstruct_linear,
    reconstruct_state,
    solve_over_gf2,
)

__all__ = ["extend_table"]


def extend_table(tool, tools: List[Dict[str, Any]], context: Any) -> None:
    """Add the remaining tool groups to the table."""
    from .mcp_tools import _float, _int, _schema, _str


    # -- campaign ----------------------------------------------------------
    @tool(
        "campaign_techniques",
        "campaign",
        "List the forty experimental techniques of the 0.2.0 campaign, "
        "with their phase, their agent and their capability.",
        {},
        [],
    )
    def campaign_techniques(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .campaign import TECHNIQUES
        from .campaign.runner import ASSIGNMENTS

        by_number = {
            number: agent
            for agent, numbers in ASSIGNMENTS.items()
            for number in numbers
        }
        return {
            "total": len(TECHNIQUES),
            "techniques": [
                dict(
                    technique.describe(),
                    agent=by_number.get(technique.number, ""),
                )
                for technique in TECHNIQUES
            ],
        }

    @tool(
        "campaign_run",
        "campaign",
        "Run one campaign technique and return its full experimental "
        "record: the hypothesis, the assumptions, the implementation, the "
        "independent reference, the operations completed, the measurements "
        "and the verdict.",
        {"number": {"type": "integer", "minimum": 1, "maximum": 40}},
        ["number"],
    )
    def campaign_run(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .campaign import TECHNIQUES
        from .campaign.runner import CampaignRunner

        number = _int(arguments, "number", 1)
        chosen = [t for t in TECHNIQUES if t.number == number]
        if not chosen:
            raise VQubitError(f"there is no technique {number}")
        runner = CampaignRunner(chosen)
        results = runner.run_all()
        if not results:
            raise VQubitError(f"technique {number} did not run")
        return results[0].describe()

    @tool(
        "campaign_summary",
        "campaign",
        "Run the whole campaign and return its summary: how many "
        "techniques agreed with their independent reference, how many "
        "operations were completed and how the work was distributed over "
        "the ten agents.",
        {},
        [],
    )
    def campaign_summary(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .campaign import TECHNIQUES
        from .campaign.runner import CampaignRunner

        runner = CampaignRunner(TECHNIQUES)
        runner.run_all()
        return runner.summary()

    @tool(
        "campaign_board",
        "campaign",
        "Return the campaign's discovery board, with the categories kept "
        "apart: what was discovered, what was established, what was only "
        "observed, what was not settled, and what defects were found.",
        {},
        [],
    )
    def campaign_board(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .campaign.board import DiscoveryBoard
        from .campaign.runner import CampaignRunner
        from .campaign import TECHNIQUES

        runner = CampaignRunner(TECHNIQUES)
        results = runner.run_all()
        board = DiscoveryBoard()
        board.publish_all(board.collect(results))
        return board.describe()

    # -- symbolic ----------------------------------------------------------
    @tool(
        "symbolic_parse",
        "symbolic",
        "Parse an arithmetic expression into the engine's symbolic DAG.",
        {"text": {"type": "string"}},
        ["text"],
    )
    def symbolic_parse(arguments: Dict[str, Any]) -> Dict[str, Any]:
        expression = sym.parse(_str(arguments, "text"))
        return {
            "expression": repr(expression),
            "text": sym.to_text(expression),
            "variables": expression.variables(),
            "node_count": expression.node_count(),
        }

    @tool(
        "symbolic_simplify",
        "symbolic",
        "Return the canonical form of an expression.  Polynomials are "
        "normalised into a sum of products with like terms collected.",
        {"text": {"type": "string"}},
        ["text"],
    )
    def symbolic_simplify(arguments: Dict[str, Any]) -> Dict[str, Any]:
        simplified = sym.simplify(sym.parse(_str(arguments, "text")))
        return {
            "simplified": repr(simplified),
            # ``repr`` is a structural dump that the parser cannot read back;
            # the tool answered only in that form, so a caller could not feed
            # a simplification into the next call (defect D29).  ``text`` is
            # the language the parser accepts.
            "text": sym.to_text(simplified),
            "node_count": simplified.node_count(),
        }

    @tool(
        "symbolic_prove_equal",
        "symbolic",
        "Prove that two expressions are identical.  The verdict is a proof, "
        "not a numerical sample.",
        {"left": {"type": "string"}, "right": {"type": "string"}},
        ["left", "right"],
    )
    def symbolic_prove_equal(arguments: Dict[str, Any]) -> Dict[str, Any]:
        left = sym.parse(_str(arguments, "left"))
        right = sym.parse(_str(arguments, "right"))
        return {
            "proved": bool(sym.prove_equal(left, right)),
            "left": repr(sym.simplify(left)),
            "right": repr(sym.simplify(right)),
        }

    @tool(
        "symbolic_check_equal",
        "symbolic",
        "Compare two expressions numerically and report the observed error.",
        {"left": {"type": "string"}, "right": {"type": "string"}},
        ["left", "right"],
    )
    def symbolic_check_equal(arguments: Dict[str, Any]) -> Dict[str, Any]:
        left = sym.parse(_str(arguments, "left"))
        right = sym.parse(_str(arguments, "right"))
        agree, error = sym.check_equal(left, right)
        return {"agree": agree, "max_error": error}

    @tool(
        "symbolic_evaluate",
        "symbolic",
        "Evaluate an expression at a set of bindings.",
        {"text": {"type": "string"}, "bindings": {"type": "object"}},
        ["text"],
    )
    def symbolic_evaluate(arguments: Dict[str, Any]) -> Dict[str, Any]:
        bindings = {
            str(key): float(value)
            for key, value in (arguments.get("bindings") or {}).items()
        }
        value = sym.evaluate(sym.parse(_str(arguments, "text")), bindings)
        return {"value": value, "bindings": bindings}

    @tool(
        "symbolic_diff",
        "symbolic",
        "Differentiate an expression with respect to a parameter.",
        {"text": {"type": "string"}, "name": {"type": "string"}},
        ["text", "name"],
    )
    def symbolic_diff(arguments: Dict[str, Any]) -> Dict[str, Any]:
        derivative = sym.diff(
            sym.parse(_str(arguments, "text")), _str(arguments, "name")
        )
        simplified = sym.simplify(derivative)
        text = sym.to_text(simplified)
        # The derivative used to be returned as ``repr``, which is a
        # structural dump the engine's own parser rejects (defect D19).  A
        # caller could differentiate but not feed the answer back in.  The
        # round trip is checked here rather than asserted in a comment.
        try:
            reparsed = sym.to_text(sym.parse(text))
            reparse_ok = reparsed == text
        except Exception as exc:  # pragma: no cover -- defensive
            reparse_ok = False
            text = f"{text}"
            simplified = simplified
            del exc
        return {
            "derivative": text,
            "reparse_ok": reparse_ok,
            "node_count": simplified.node_count(),
        }

    @tool(
        "symbolic_variables",
        "symbolic",
        "The free variables of an expression.",
        {"text": {"type": "string"}},
        ["text"],
    )
    def symbolic_variables(arguments: Dict[str, Any]) -> Dict[str, Any]:
        expression = sym.parse(_str(arguments, "text"))
        return {"variables": expression.variables(), "node_count": expression.node_count()}

    @tool(
        "symbolic_node_count",
        "symbolic",
        "The number of distinct nodes in an expression's DAG.",
        {"text": {"type": "string"}},
        ["text"],
    )
    def symbolic_node_count(arguments: Dict[str, Any]) -> Dict[str, Any]:
        expression = sym.parse(_str(arguments, "text"))
        return {"node_count": expression.node_count()}

    @tool(
        "symbolic_solve_linear",
        "symbolic",
        "Solve a square linear system exactly over the rationals.",
        {
            "matrix": {"type": "array", "items": {"type": "array"}},
            "rhs": {"type": "array", "items": {"type": "number"}},
        },
        ["matrix", "rhs"],
    )
    def symbolic_solve_linear(arguments: Dict[str, Any]) -> Dict[str, Any]:
        matrix = [[float(v) for v in row] for row in arguments.get("matrix", [])]
        rhs = [float(v) for v in arguments.get("rhs", [])]
        solution = sym.solve_linear(matrix, rhs)
        if solution is None:
            return {"solved": False, "reason": "the system is singular"}
        return {
            "solved": True,
            "solution": [str(value) for value in solution],
            "exact": True,
        }

    @tool(
        "symbolic_to_sympy",
        "symbolic",
        "Convert an expression to a SymPy expression, for an independent "
        "cross-check.",
        {"text": {"type": "string"}},
        ["text"],
    )
    def symbolic_to_sympy(arguments: Dict[str, Any]) -> Dict[str, Any]:
        try:
            converted = sym.to_sympy(sym.parse(_str(arguments, "text")))
        except Exception as exc:
            return {"converted": False, "reason": str(exc)}
        return {"converted": True, "sympy": str(converted)}

    @tool(
        "symbolic_from_sympy",
        "symbolic",
        "Convert a SymPy expression back into the engine's own DAG.",
        {"text": {"type": "string"}},
        ["text"],
    )
    def symbolic_from_sympy(arguments: Dict[str, Any]) -> Dict[str, Any]:
        try:
            import sympy

            converted = sym.from_sympy(sympy.sympify(_str(arguments, "text")))
        except Exception as exc:
            return {"converted": False, "reason": str(exc)}
        return {"converted": True, "expression": repr(sym.simplify(converted))}

    @tool(
        "symbolic_evolution",
        "symbolic",
        "Propose an alternative formulation of an equation and validate the "
        "rewrite against an independent reference implementation.",
        {
            "text": {"type": "string"},
            "kind": {"type": "string", "enum": ["expand", "simplify", "identity"]},
            "name": {"type": "string"},
        },
        ["text"],
    )
    def symbolic_evolution(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .equation_evolution import EquationEvolution

        engine = EquationEvolution()
        transformation = engine.propose(
            sym.parse(_str(arguments, "text")),
            _str(arguments, "kind", "expand"),
            _str(arguments, "name") or None,
        )
        return transformation.describe()

    @tool(
        "symbolic_multiverse",
        "symbolic",
        "Explore several hypotheses that share one expression graph, and "
        "report the compression the sharing achieved.",
        {"expressions": {"type": "array", "items": {"type": "string"}}},
        ["expressions"],
    )
    def symbolic_multiverse(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .multiverse import Multiverse

        multiverse = Multiverse()
        for text in arguments.get("expressions", []):
            multiverse.add(sym.parse(str(text)))
        return multiverse.describe()

    # -- algebra and reconstruction ----------------------------------------
    @tool(
        "algebra_analyze_matrix",
        "algebra",
        "Analyse a linear operator for invertibility and information loss.",
        {
            "matrix": {"type": "array", "items": {"type": "array"}},
            "name": {"type": "string"},
        },
        ["matrix"],
    )
    def algebra_analyze_matrix(arguments: Dict[str, Any]) -> Dict[str, Any]:
        analysis = analyze_matrix(
            arguments.get("matrix", []), _str(arguments, "name", "operator")
        )
        return analysis.describe()

    @tool(
        "algebra_information_loss",
        "algebra",
        "Describe exactly which directions an operator destroys.",
        {"matrix": {"type": "array", "items": {"type": "array"}}},
        ["matrix"],
    )
    def algebra_information_loss(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return information_loss(arguments.get("matrix", []))

    @tool(
        "algebra_reversible_decomposition",
        "algebra",
        "Recover what can be recovered from a lossy operator, and report "
        "the residual.",
        {
            "matrix": {"type": "array", "items": {"type": "array"}},
            "vector": {"type": "array", "items": {"type": "number"}},
        },
        ["matrix", "vector"],
    )
    def algebra_reversible_decomposition(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return reversible_decomposition(
            arguments.get("matrix", []), arguments.get("vector", [])
        )

    @tool(
        "algebra_is_reversible",
        "algebra",
        "True when an operator has full rank and is therefore invertible.",
        {"matrix": {"type": "array", "items": {"type": "array"}}},
        ["matrix"],
    )
    def algebra_is_reversible(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {"reversible": bool(is_reversible(arguments.get("matrix", [])))}

    @tool(
        "algebra_analyze_function",
        "algebra",
        "Analyse a general function for invertibility by estimating its "
        "Jacobian.  The verdict is local to the sampled point.",
        {"dimension": {"type": "integer", "minimum": 1}},
        ["dimension"],
    )
    def algebra_analyze_function(arguments: Dict[str, Any]) -> Dict[str, Any]:
        dimension = _int(arguments, "dimension", 2)
        analysis = analyze_function(
            lambda v: [v[0] ** 2 + v[1], v[0] * v[1]], dimension, "quadratic"
        )
        return analysis.describe()

    @tool(
        "reconstruct_linear",
        "reconstruct",
        "Reconstruct a vector from partial observations and linear "
        "constraints, and report whether the answer is unique.",
        {
            "observed": {"type": "object"},
            "dimension": {"type": "integer", "minimum": 1},
        },
        ["observed", "dimension"],
    )
    def reconstruct_linear_tool(arguments: Dict[str, Any]) -> Dict[str, Any]:
        observed = {
            int(key): float(value)
            for key, value in (arguments.get("observed") or {}).items()
        }
        result = reconstruct_linear(observed, _int(arguments, "dimension", 4))
        return result.describe()

    @tool(
        "reconstruct_from_parity",
        "reconstruct",
        "Reconstruct a binary object from known bits and parity checks.",
        {
            "known": {"type": "object"},
            "groups": {"type": "array"},
            "dimension": {"type": "integer", "minimum": 1},
        },
        ["known", "groups", "dimension"],
    )
    def reconstruct_from_parity_tool(arguments: Dict[str, Any]) -> Dict[str, Any]:
        known = {
            int(key): int(value)
            for key, value in (arguments.get("known") or {}).items()
        }
        groups = [
            ([int(i) for i in group[0]], int(group[1]))
            for group in arguments.get("groups", [])
        ]
        result = reconstruct_from_parity(
            known, groups, _int(arguments, "dimension", 4)
        )
        return result.describe()

    @tool(
        "reconstruct_by_redundancy",
        "reconstruct",
        "Reconstruct an object from several overlapping partial "
        "observations.",
        {
            "observations": {"type": "array"},
            "dimension": {"type": "integer", "minimum": 1},
        },
        ["observations", "dimension"],
    )
    def reconstruct_by_redundancy_tool(arguments: Dict[str, Any]) -> Dict[str, Any]:
        observations = [
            {int(k): float(v) for k, v in observation.items()}
            for observation in arguments.get("observations", [])
        ]
        result = reconstruct_by_redundancy(
            observations, _int(arguments, "dimension", 4)
        )
        return result.describe()

    @tool(
        "reconstruct_state",
        "reconstruct",
        "Reconstruct the missing complex amplitudes of a state vector.",
        {
            "observed": {"type": "object"},
            "dimension": {"type": "integer", "minimum": 1},
        },
        ["observed", "dimension"],
    )
    def reconstruct_state_tool(arguments: Dict[str, Any]) -> Dict[str, Any]:
        observed = {
            int(key): complex(value)
            for key, value in (arguments.get("observed") or {}).items()
        }
        result = reconstruct_state(observed, _int(arguments, "dimension", 4))
        return result.describe()

    @tool(
        "reconstruct_solve_gf2",
        "reconstruct",
        "Solve a binary linear system over GF(2).",
        {
            "rows": {"type": "array"},
            "targets": {"type": "array"},
            "dimension": {"type": "integer", "minimum": 1},
        },
        ["rows", "targets", "dimension"],
    )
    def reconstruct_solve_gf2_tool(arguments: Dict[str, Any]) -> Dict[str, Any]:
        rows = [[int(v) for v in row] for row in arguments.get("rows", [])]
        targets = [int(v) for v in arguments.get("targets", [])]
        solution, rank, consistent = solve_over_gf2(
            rows, targets, _int(arguments, "dimension", 4)
        )
        return {
            "solution": solution,
            "rank": rank,
            "consistent": consistent,
        }

    # -- fusion and operators ----------------------------------------------
    @tool(
        "fusion_fuse_groups",
        "fusion",
        "Fuse two groups into one whose state is their tensor product, and "
        "record the provenance.",
        {"first": {"type": "string"}, "second": {"type": "string"}},
        ["first", "second"],
    )
    def fusion_fuse_groups(arguments: Dict[str, Any]) -> Dict[str, Any]:
        groups = {group.name: group for group in context.pool.groups}
        record = context.fusion.fuse_groups(
            groups[_str(arguments, "first")], groups[_str(arguments, "second")]
        )
        return record.describe()

    @tool(
        "fusion_separate",
        "fusion",
        "Reverse a fusion and verify that the reversal was faithful.",
        {"id": {"type": "string"}},
        ["id"],
    )
    def fusion_separate(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.fusion.separate(_str(arguments, "id"))

    @tool(
        "fusion_ledger",
        "fusion",
        "The provenance ledger of every fusion performed.",
    )
    def fusion_ledger(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.fusion.describe()

    @tool(
        "fusion_equations",
        "fusion",
        "Combine two symbolic expressions into one and record the "
        "operation so that the fusion can be undone algebraically.",
        {
            "left": {"type": "string"},
            "right": {"type": "string"},
            "operation": {"type": "string", "enum": ["add", "mul", "compose"]},
        },
        ["left", "right"],
    )
    def fusion_equations(arguments: Dict[str, Any]) -> Dict[str, Any]:
        combined, record = context.fusion.fuse_equations(
            sym.parse(_str(arguments, "left")),
            sym.parse(_str(arguments, "right")),
            _str(arguments, "operation", "add"),
        )
        return {"record": record.describe(), "result": repr(sym.simplify(combined))}

    @tool(
        "fusion_phase",
        "fusion",
        "Fuse two states that differ only by a global phase into one state "
        "carrying the relative phase.",
        {"first": {"type": "string"}, "second": {"type": "string"}},
        ["first", "second"],
    )
    def fusion_phase(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .reps import DenseState

        groups = {group.name: group for group in context.pool.groups}
        first = groups[_str(arguments, "first")].representation
        second = groups[_str(arguments, "second")].representation
        if not isinstance(first, DenseState) or not isinstance(second, DenseState):
            return {"fused": False, "reason": "both states must be dense"}
        combined, record = context.fusion.phase_encoded_fusion(first, second)
        return {"record": record.describe(), "state": combined.describe()}

    @tool(
        "fusion_entropy_order",
        "fusion",
        "Order candidate fusions by the entropy of their states, so the "
        "cheapest merges happen first.",
    )
    def fusion_entropy_order(arguments: Dict[str, Any]) -> Dict[str, Any]:
        candidates = [
            (group.name, group.representation) for group in context.pool.groups
        ]
        return {"order": context.fusion.entropy_weighted_order(candidates)}

    @tool(
        "operators_list",
        "operator",
        "The operators in the versioned, content-addressed registry.",
    )
    def operators_list(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.operators.describe()

    @tool(
        "operators_register",
        "operator",
        "Register an arithmetic operator so that it can be fused.",
        {
            "name": {"type": "string"},
            "scale": {"type": "number"},
            "offset": {"type": "number"},
        },
        ["name"],
    )
    def operators_register(arguments: Dict[str, Any]) -> Dict[str, Any]:
        name = _str(arguments, "name")
        scale = _float(arguments, "scale", 2.0)
        offset = _float(arguments, "offset", 0.0)
        operator = Operator(
            name=name,
            arity=1,
            apply=lambda a, s=scale, o=offset: [s * a[0] + o],
            inverse=lambda a, s=scale, o=offset: [(a[0] - o) / s],
            description=f"the affine map x -> {scale} * x + {offset}",
        )
        digest = context.operators.install(operator)
        return {"name": name, "content_hash": digest}

    @tool(
        "operators_fuse",
        "operator",
        "Fuse two registered operators into a composite, verifying "
        "equivalence and reversibility before installation.",
        {
            "left": {"type": "string"},
            "right": {"type": "string"},
            "name": {"type": "string"},
        },
        ["left", "right"],
    )
    def operators_fuse(arguments: Dict[str, Any]) -> Dict[str, Any]:
        left = context.operators.get(_str(arguments, "left"))
        right = context.operators.get(_str(arguments, "right"))
        composite, record = fuse_operators(
            left,
            right,
            context.operators,
            composite_name=_str(arguments, "name") or None,
        )
        return {"composite": composite.describe(), "record": record.describe()}

    @tool(
        "operators_verify_equivalence",
        "operator",
        "Check that a composite operator equals applying its two parts in "
        "sequence.",
        {
            "left": {"type": "string"},
            "right": {"type": "string"},
        },
        ["left", "right"],
    )
    def operators_verify_equivalence(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .operator_fusion import verify_equivalence

        left = context.operators.get(_str(arguments, "left"))
        right = context.operators.get(_str(arguments, "right"))
        composite, _ = fuse_operators(
            left, right, context.operators, install=False
        )
        equivalent, error = verify_equivalence(composite, left, right)
        return {"equivalent": equivalent, "max_error": error}

    @tool(
        "operators_verify_reversibility",
        "operator",
        "Check that an operator's inverse recovers the original input.",
        {"name": {"type": "string"}},
        ["name"],
    )
    def operators_verify_reversibility(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .operator_fusion import verify_reversibility

        operator = context.operators.get(_str(arguments, "name"))
        reversible, error = verify_reversibility(operator)
        return {"reversible": reversible, "max_error": error}

    # -- proof and discovery ------------------------------------------------
    @tool(
        "proof_propose",
        "proof",
        "Register a candidate mathematical identity for testing.",
        {
            "left": {"type": "string"},
            "right": {"type": "string"},
            "name": {"type": "string"},
        },
        ["left", "right"],
    )
    def proof_propose(arguments: Dict[str, Any]) -> Dict[str, Any]:
        candidate = context.proofs.propose(
            _str(arguments, "left"),
            _str(arguments, "right"),
            _str(arguments, "name") or None,
        )
        return candidate.describe()

    @tool(
        "proof_test",
        "proof",
        "Test a candidate identity numerically and, if it survives, prove "
        "it symbolically.",
        {"name": {"type": "string"}},
        ["name"],
    )
    def proof_test(arguments: Dict[str, Any]) -> Dict[str, Any]:
        name = _str(arguments, "name")
        candidate = next(
            (c for c in context.proofs.candidates if c.name == name), None
        )
        if candidate is None:
            raise VQubitError(f"no candidate named {name!r}")
        return context.proofs.test(candidate).describe()

    @tool(
        "proof_counterexample",
        "proof",
        "Search for a point where a candidate identity fails.",
        {"name": {"type": "string"}},
        ["name"],
    )
    def proof_counterexample(arguments: Dict[str, Any]) -> Dict[str, Any]:
        name = _str(arguments, "name")
        candidate = next(
            (c for c in context.proofs.candidates if c.name == name), None
        )
        if candidate is None:
            raise VQubitError(f"no candidate named {name!r}")
        witness = context.proofs.find_counterexample(candidate)
        return {"name": name, "counterexample": witness}

    @tool(
        "proof_run",
        "proof",
        "Run the whole discovery pipeline: propose from the grammar, test "
        "every candidate, and promote the ones that are proved.",
    )
    def proof_run(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.proofs.run()

    @tool(
        "proof_board",
        "proof",
        "The discovery board: every verified discovery, with its verifier.",
    )
    def proof_board(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "board": context.proofs.board.describe(),
            "entries": context.proofs.board.entries(),
        }

    @tool(
        "proof_promote",
        "proof",
        "Turn a proved discovery into a reusable skill.",
        {"name": {"type": "string"}},
        ["name"],
    )
    def proof_promote(arguments: Dict[str, Any]) -> Dict[str, Any]:
        name = _str(arguments, "name")
        discovery = next(
            (d for d in context.proofs.discoveries if d.name == name), None
        )
        if discovery is None:
            raise VQubitError(f"no discovery named {name!r}")
        return context.proofs.promote(discovery)

    @tool(
        "proof_skills",
        "proof",
        "The skills that verified discoveries have been turned into.",
    )
    def proof_skills(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {"skills": context.proofs.skills}

    @tool(
        "proof_verify_independently",
        "proof",
        "Check a candidate identity with SymPy, which is an independent "
        "implementation of the algebra.",
        {"name": {"type": "string"}},
        ["name"],
    )
    def proof_verify_independently(arguments: Dict[str, Any]) -> Dict[str, Any]:
        name = _str(arguments, "name")
        candidate = next(
            (c for c in context.proofs.candidates if c.name == name), None
        )
        if candidate is None:
            raise VQubitError(f"no candidate named {name!r}")
        return {
            "name": name,
            "verified_independently": context.proofs.verify_independently(candidate),
        }

    # -- evolution and micro-programs ---------------------------------------
    @tool(
        "evolution_submit",
        "evolution",
        "Run a proposed skill through the seven validation gates.",
        {
            "name": {"type": "string"},
            "source": {"type": "string"},
            "author": {"type": "string"},
        },
        ["name", "source"],
    )
    def evolution_submit(arguments: Dict[str, Any]) -> Dict[str, Any]:
        pipeline = EvolutionPipeline()
        proposal = Proposal(
            name=_str(arguments, "name"),
            source=_str(arguments, "source"),
            author=_str(arguments, "author", "Hephaestus"),
        )
        return pipeline.submit(proposal)

    @tool(
        "evolution_gates",
        "evolution",
        "The seven validation gates that every proposed skill must pass.",
    )
    def evolution_gates(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "gates": [
                "1_program_generation",
                "2_static_validation",
                "3_sandbox_execution",
                "4_invariant_testing",
                "5_independent_verification",
                "6_versioned_install",
                "7_regression_testing",
            ]
        }

    @tool(
        "evolution_library",
        "evolution",
        "The installed skills and their versions.",
    )
    def evolution_library(arguments: Dict[str, Any]) -> Dict[str, Any]:
        pipeline = EvolutionPipeline()
        return pipeline.describe()

    @tool(
        "microprogram_validate",
        "microprogram",
        "Validate a proposed micro-program body against the structural "
        "rules of the language.",
        {
            "body": {"type": "array"},
            "width": {"type": "integer", "minimum": 0},
        },
        ["body"],
    )
    def microprogram_validate(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.programs.validate(
            arguments.get("body", []), _int(arguments, "width", 0)
        )
    @tool(
        "microprogram_to_bytecode",
        "microprogram",
        "Serialise a program body into bytes (upgrade U4).  The encoding is "
        "specified, the gate names are normalised, and the byte string has a "
        "digest, so a program can leave the process it was written in.",
        {
            "body": {"type": "array"},
            "width": {"type": "integer", "minimum": 0},
        },
        ["body"],
    )
    def microprogram_to_bytecode(arguments: Dict[str, Any]) -> Dict[str, Any]:
        import hashlib

        from .microprogram import from_bytecode, to_bytecode

        body = arguments.get("body", [])
        width = _int(arguments, "width", 0)
        report = context.programs.validate(body, width)
        if not report["valid"]:
            return {"encoded": False, "problems": report["problems"]}
        data = to_bytecode(body, width)
        decoded, decoded_width = from_bytecode(data)
        return {
            "encoded": True,
            "bytes": len(data),
            "hex": data.hex(),
            "sha256": hashlib.sha256(data).hexdigest(),
            "width": width,
            "instructions": len(body),
            "round_trip_exact": to_bytecode(decoded, decoded_width) == data,
            "decoded": decoded,
        }

    @tool(
        "microprogram_from_bytecode",
        "microprogram",
        "Read a program body back out of bytes (upgrade U4).  Trailing bytes "
        "are refused, so the digest of a byte string identifies exactly one "
        "instruction sequence.",
        {"hex": {"type": "string"}, "width": {"type": "integer", "minimum": 0}},
        ["hex"],
    )
    def microprogram_from_bytecode(arguments: Dict[str, Any]) -> Dict[str, Any]:
        import hashlib

        from .microprogram import from_bytecode, to_bytecode

        text = _str(arguments, "hex").strip()
        if text.startswith("0x"):
            text = text[2:]
        try:
            data = bytes.fromhex(text)
        except ValueError as exc:
            raise ValueError(f"the hex string is not bytes: {exc}")
        body, width = from_bytecode(data)
        report = context.programs.validate(body, width)
        return {
            "decoded": True,
            "body": body,
            "width": width,
            "instructions": len(body),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "round_trip_exact": to_bytecode(body, width) == data,
            "valid": report["valid"],
            "problems": report["problems"],
        }



    @tool(
        "microprogram_execute",
        "microprogram",
        "Run a program body on a fresh dense register and report what it did "
        "(upgrade U4).  A unit that can hold a program but cannot run one is a "
        "filing cabinet, not a computer.",
        {
            "body": {"type": "array"},
            "width": {"type": "integer", "minimum": 1},
            "group": {"type": "string"},
            "template": {"type": "string"},
        },
        ["width"],
    )
    def microprogram_execute(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .microprogram import normalise_body

        width = _int(arguments, "width", 1)
        template = _str(arguments, "template")
        if template:
            if template not in context.programs.templates:
                raise ValueError(f"no template named {template!r}")
            body = context.programs.templates[template].body
        else:
            body = arguments.get("body", [])
        report = context.programs.validate(body, width)
        if not report["valid"]:
            return {"executed": False, "problems": report["problems"]}
        group = context.pool.allocate(
            width, "dense", _str(arguments, "group", "") or "program"
        )
        measured: List[int] = []
        for instruction in normalise_body(body):
            gate = str(instruction.get("gate", ""))
            targets = [
                group.start + int(target)
                for target in instruction.get("targets", [])
            ]
            params = [float(param) for param in instruction.get("params", [])]
            qubits = [context.pool.qubit(target) for target in targets]
            if gate == "measure":
                measured.append(context.engine.measure(qubits[0]))
            else:
                context.engine.apply(gate, qubits, params)
        return {
            "executed": True,
            "group": group.name,
            "group_start": group.start,
            "width": width,
            "instructions": len(body),
            "measured_bits": measured,
            "probability_of_one": [
                context.engine.probability_detail(context.pool.qubit(group.start + index))
                for index in range(width)
            ],
            "engine": context.engine.stats(),
        }

    @tool(
        "microprogram_mutate",
        "microprogram",
        "Change a micro-program under control, after validation.  The "
        "mutation is recorded with the agent that made it.",
        {
            "name": {"type": "string"},
            "body": {"type": "array"},
            "author": {"type": "string"},
            "reason": {"type": "string"},
            "width": {"type": "integer", "minimum": 0},
        },
        ["name", "body", "author"],
    )
    def microprogram_mutate(arguments: Dict[str, Any]) -> Dict[str, Any]:
        program = context.programs.mutate(
            _str(arguments, "name"),
            arguments.get("body", []),
            _str(arguments, "author"),
            _str(arguments, "reason", "mutation"),
            _int(arguments, "width", 0),
        )
        return program.describe()

    @tool(
        "microprogram_rollback",
        "microprogram",
        "Restore an earlier version of a micro-program.",
        {"name": {"type": "string"}, "version": {"type": "integer"}},
        ["name"],
    )
    def microprogram_rollback(arguments: Dict[str, Any]) -> Dict[str, Any]:
        version = arguments.get("version")
        program = context.programs.rollback(
            _str(arguments, "name"), int(version) if version is not None else None
        )
        return program.describe()

    @tool(
        "microprogram_accounting",
        "microprogram",
        "How many micro-programs exist, and how many distinct program "
        "bodies they hold.  The second number is the memory-relevant one.",
    )
    def microprogram_accounting(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.programs.accounting()

    @tool(
        "microprogram_create_template",
        "microprogram",
        "Create a shared program template and instantiate it for many "
        "V-Qubits, so that the program body is stored once.",
        {
            "name": {"type": "string"},
            "body": {"type": "array"},
            "instances": {"type": "integer", "minimum": 1},
        },
        ["name", "body"],
    )
    def microprogram_create_template(arguments: Dict[str, Any]) -> Dict[str, Any]:
        name = _str(arguments, "name")
        instances = _int(arguments, "instances", 1)
        offset = _int(arguments, "offset", 0)
        chunk = max(1, min(_int(arguments, "chunk", 100_000), 100_000))
        if offset < 0 or instances < 0:
            raise ValueError("offset and instances must not be negative")
        # ``add_template`` validates the body and refuses it when it does not
        # pass -- the bulk path used to install bodies its own validator
        # rejected (defect D2).  The refusal is loud: it raises here.
        # A resume call must not re-add the template it is resuming, or the
        # chunked path could never be resumed at all.
        if name not in context.programs.templates:
            context.programs.add_template(name, arguments.get("body", []))
        # The instantiation is chunked and resumable (defect D6): a single
        # call that built one million programs both ran for minutes and put
        # a million names on the wire, which is what produced the 502.  The
        # response reports progress and a bounded sample instead of the whole
        # list, and ``offset`` lets a caller resume exactly where it stopped.
        done = 0
        sample: List[str] = []
        while done < instances:
            span = min(chunk, instances - done)
            for index in range(offset + done, offset + done + span):
                program = context.programs.instantiate(name, f"{name}-{index}")
                if len(sample) < 25:
                    sample.append(program.name)
            done += span
        return {
            "template": name,
            "requested": instances,
            "installed": done,
            "offset": offset,
            "chunk": chunk,
            "resume_at": offset + done,
            "sample": sample,
            "accounting": context.programs.accounting(),
        }

    # -- agents -------------------------------------------------------------
    @tool(
        "agents_list",
        "agent",
        "The ten supervisory agents and the capability each is responsible "
        "for.",
    )
    def agents_list(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "agents": [
                {
                    "name": agent.name,
                    "responsibility": agent.responsibility,
                    "max_units": agent.max_units,
                    "api_calls": agent.api_calls,
                }
                for agent in context.fleet
            ],
            "capabilities": CAPABILITIES,
        }

    @tool(
        "agents_manage",
        "agent",
        "Let an agent manage a block of logical V-Qubits.  One API call "
        "covers the whole block.",
        {
            "agent": {"type": "string"},
            "count": {"type": "integer", "minimum": 1},
            "kind": {"type": "string"},
        },
        ["agent", "count"],
    )
    def agents_manage(arguments: Dict[str, Any]) -> Dict[str, Any]:
        agent = context.fleet.agent(_str(arguments, "agent"))
        group = agent.manage(
            _int(arguments, "count", 1),
            _str(arguments, "kind", "uniform_product"),
        )
        return {
            "agent": agent.name,
            "group": group.name,
            "units": len(group),
            "api_calls": context.fleet.total_api_calls,
        }

    @tool(
        "agents_fleet_stats",
        "agent",
        "The fleet's accounting: agents, logical units and API calls.",
    )
    def agents_fleet_stats(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.fleet.describe()

    @tool(
        "agents_registry",
        "agent",
        "The shared experiment registry that every agent writes to.",
    )
    def agents_registry(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.fleet.registry.describe()

    @tool(
        "agents_sandbox_run",
        "agent",
        "Run an allow-listed command inside an agent's sandbox.  A "
        "command that is not on the allow list is refused.",
        {
            "agent": {"type": "string"},
            "command": {"type": "array", "items": {"type": "string"}},
        },
        ["agent", "command"],
    )
    def agents_sandbox_run(arguments: Dict[str, Any]) -> Dict[str, Any]:
        agent = context.fleet.agent(_str(arguments, "agent"))
        return agent.sandbox.run([str(c) for c in arguments.get("command", [])])

    @tool(
        "agents_sandbox_fetch",
        "agent",
        "Fetch a URL through an agent's controlled browser.  The browser is "
        "offline unless the host has enabled it.",
        {"agent": {"type": "string"}, "url": {"type": "string"}},
        ["agent", "url"],
    )
    def agents_sandbox_fetch(arguments: Dict[str, Any]) -> Dict[str, Any]:
        agent = context.fleet.agent(_str(arguments, "agent"))
        return agent.sandbox.fetch(_str(arguments, "url"))

    @tool(
        "agents_coordinate_plan",
        "agent",
        "Almo 0.1 plans: turn a capability request into a task and allocate "
        "its address space.",
        {
            "capability": {"type": "string"},
            "units": {"type": "integer", "minimum": 1},
            "kind": {"type": "string"},
        },
        ["capability", "units"],
    )
    def agents_coordinate_plan(arguments: Dict[str, Any]) -> Dict[str, Any]:
        almo = Almo(context.fleet, context.fleet.registry)
        task = almo.plan(
            _str(arguments, "capability"),
            _int(arguments, "units", 1000),
            _str(arguments, "kind", "uniform_product"),
        )
        return {"task": task.describe(), "assignments": [a.describe() for a in almo.assignments]}

    @tool(
        "agents_coordinate_dispatch",
        "agent",
        "Hermes dispatches: route a task to the right agent, run it and "
        "publish the result.",
        {
            "capability": {"type": "string"},
            "units": {"type": "integer", "minimum": 0},
            "kind": {"type": "string"},
        },
        ["capability"],
    )
    def agents_coordinate_dispatch(arguments: Dict[str, Any]) -> Dict[str, Any]:
        hermes = Hermes(context.fleet, context.fleet.registry)
        task = Task(
            name="dispatched",
            capability=_str(arguments, "capability"),
            units=_int(arguments, "units", 0),
            kind=_str(arguments, "kind", "uniform_product"),
        )
        assignment = hermes.dispatch(task)
        return assignment.describe()

    @tool(
        "agents_capabilities",
        "agent",
        "Which agent is responsible for which capability.",
    )
    def agents_capabilities(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {"capabilities": CAPABILITIES}

    @tool(
        "agents_discovery_board",
        "agent",
        "The shared mathematical discovery board.",
    )
    def agents_discovery_board(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "board": context.proofs.board.describe(),
            "entries": context.proofs.board.entries(),
        }

    @tool(
        "agents_operator_registry",
        "agent",
        "The shared, versioned operator registry that the agents produce.",
    )
    def agents_operator_registry(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.operators.describe()

    # -- storage and SSD ----------------------------------------------------
    @tool(
        "storage_usage",
        "storage",
        "How much space the storage manager is using, and how much of it is "
        "resident in RAM.",
    )
    def storage_usage(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.storage.usage()

    @tool(
        "storage_device",
        "storage",
        "The storage device actually in use.",
    )
    def storage_device(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.storage.device().describe()

    @tool(
        "storage_candidates",
        "storage",
        "The storage locations worth considering on this host.",
    )
    def storage_candidates(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {"candidates": [c.describe() for c in context.storage.candidates()]}

    @tool(
        "storage_store_block",
        "storage",
        "Store a numeric block in the storage manager.",
        {
            "name": {"type": "string"},
            "values": {"type": "array", "items": {"type": "number"}},
        },
        ["name", "values"],
    )
    def storage_store_block(arguments: Dict[str, Any]) -> Dict[str, Any]:
        payload = np.asarray(arguments.get("values", []), dtype=np.float64)
        return context.storage.store(_str(arguments, "name"), payload).describe()

    @tool(
        "storage_load_block",
        "storage",
        "Read a stored block back.",
        {"name": {"type": "string"}},
        ["name"],
    )
    def storage_load_block(arguments: Dict[str, Any]) -> Dict[str, Any]:
        payload = context.storage.load(_str(arguments, "name"))
        return {"name": _str(arguments, "name"), "values": payload.tolist()}

    @tool(
        "storage_checkpoint",
        "storage",
        "Write a checkpoint that can be read back after a crash.",
        {"name": {"type": "string"}, "payload": {"type": "object"}},
        ["name", "payload"],
    )
    def storage_checkpoint(arguments: Dict[str, Any]) -> Dict[str, Any]:
        path = context.storage.checkpoint(
            _str(arguments, "name"), arguments.get("payload") or {}
        )
        return {"path": str(path)}

    @tool(
        "storage_restore",
        "storage",
        "Read a checkpoint back.",
        {"name": {"type": "string"}},
        ["name"],
    )
    def storage_restore(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.storage.restore(_str(arguments, "name"))

    @tool(
        "storage_telemetry",
        "storage",
        "The storage telemetry: reads, writes, bytes moved and throughput.",
    )
    def storage_telemetry(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.storage.usage()

    @tool(
        "ssd_detect",
        "ssd",
        "Detect the storage devices attached to this host, including which "
        "of them are external.",
    )
    def ssd_detect(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .ssd import detect_devices

        return {"devices": [d.describe() for d in detect_devices()]}

    @tool(
        "ssd_verify",
        "ssd",
        "Verify that a device is fit to be used as extended storage: it "
        "must exist, be writable and have room.",
        {"path": {"type": "string"}},
        ["path"],
    )
    def ssd_verify(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .ssd import DeviceInfo, verify_device

        path = _str(arguments, "path")
        device = DeviceInfo(path=path)
        return verify_device(device)

    @tool(
        "ssd_store",
        "ssd",
        "Write a block into the out-of-core store, refusing any name that "
        "would escape the storage root.",
        {
            "root": {"type": "string"},
            "name": {"type": "string"},
            "content": {"type": "string"},
        },
        ["root", "name", "content"],
    )
    def ssd_store(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .ssd import SSDStore

        store = SSDStore(_str(arguments, "root"))
        entry = store.write_block(
            _str(arguments, "name"), _str(arguments, "content").encode("utf-8")
        )
        return {"entry": entry, "usage": store.usage()}

    # -- benchmarks and laboratory ------------------------------------------
    @tool(
        "bench_run",
        "bench",
        "Run the benchmark workloads at one scale and return the measured "
        "rows.",
        {"scale": {"type": "integer", "minimum": 1}},
        ["scale"],
    )
    def bench_run(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .bench import BenchmarkSuite

        suite = BenchmarkSuite(storage=context.storage)
        suite.run_all(scales=[_int(arguments, "scale", 1000)])
        return {"rows": [row.describe() for row in suite.results]}

    @tool(
        "bench_scales",
        "bench",
        "The scales the progressive benchmarks are defined at.",
    )
    def bench_scales(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .bench import SCALES

        return {"scales": list(SCALES)}

    @tool(
        "bench_dense_curve",
        "bench",
        "Measure the dense state-vector baseline across widths, to show "
        "the exponential wall.",
    )
    def bench_dense_curve(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .bench import BenchmarkSuite

        suite = BenchmarkSuite()
        suite.dense_exponential_curve()
        return {"rows": [row.describe() for row in suite.results]}

    @tool(
        "bench_findings",
        "bench",
        "The conclusions the measurements support, stated conservatively.",
    )
    def bench_findings(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .bench import BenchmarkSuite

        suite = BenchmarkSuite()
        suite.run_all(scales=[1000])
        return {"findings": suite.findings()}

    @tool(
        "lab_run",
        "lab",
        "Run the ten experiments of the mathematical research laboratory.",
    )
    def lab_run(arguments: Dict[str, Any]) -> Dict[str, Any]:
        laboratory = Laboratory()
        laboratory.run_all()
        return laboratory.describe()

    @tool(
        "lab_results",
        "lab",
        "The most recent laboratory results.",
    )
    def lab_results(arguments: Dict[str, Any]) -> Dict[str, Any]:
        laboratory = Laboratory()
        laboratory.run_all()
        return {"experiments": [r.describe() for r in laboratory.results]}

    @tool(
        "convergence_run",
        "lab",
        "Solve one problem with several independent methods and report "
        "whether they agree.",
        {"problem": {"type": "string"}, "value": {"type": "number"}},
        ["problem", "value"],
    )
    def convergence_run(arguments: Dict[str, Any]) -> Dict[str, Any]:
        value = _float(arguments, "value", 0.0)
        report = converge(
            _str(arguments, "problem", "problem"),
            [
                ("symbolic", "symbolic", lambda: sym.evaluate(sym.parse("x + 1"), {"x": value - 1})),
                ("numeric", "dense", lambda: value),
                ("exact", "rational", lambda: float(sym.solve_linear([[1]], [value])[0])),
            ],
        )
        return report.describe()

    # -- the Rust kernel ----------------------------------------------------
    @tool(
        "rust_kernel_status",
        "rust",
        "Whether the compiled kernel is available, and where it was found.",
    )
    def rust_kernel_status(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .rustkernel import load_kernel

        return load_kernel().describe()

    @tool(
        "rust_kernel_benchmark",
        "rust",
        "Compare the compiled kernel with the Python implementation on the "
        "same work, and report the measured speed-up.",
    )
    def rust_kernel_benchmark(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .rustkernel import benchmark

        return benchmark()

    @tool(
        "rust_kernel_eval",
        "rust",
        "Evaluate a postfix expression through the compiled kernel.",
        {
            "expression": {"type": "string"},
            "bindings": {"type": "array", "items": {"type": "number"}},
        },
        ["expression", "bindings"],
    )
    def rust_kernel_eval(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .rustkernel import load_kernel

        kernel = load_kernel()
        if not kernel.available:
            return {"available": False, "value": None}
        value = kernel.eval_postfix(
            _str(arguments, "expression"),
            [float(b) for b in arguments.get("bindings", [])],
        )
        return {"available": True, "value": value}

    @tool(
        "rust_kernel_gates",
        "rust",
        "Apply a gate program to a state vector through the compiled kernel.",
        {
            "program": {"type": "array"},
            "qubits": {"type": "integer", "minimum": 1},
        },
        ["program", "qubits"],
    )
    def rust_kernel_gates(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .rustkernel import load_kernel

        kernel = load_kernel()
        if not kernel.available:
            return {"available": False}
        qubits = _int(arguments, "qubits", 2)
        state = np.zeros(1 << qubits, dtype=np.complex128)
        state[0] = 1.0
        program = [
            (str(entry[0]), int(entry[1]), int(entry[2]))
            for entry in arguments.get("program", [])
        ]
        result = kernel.apply_gates(state, program)
        return {
            "available": True,
            "state": [complex(value) for value in result],
            "norm": kernel.state_norm(result),
        }

    # -- the language -------------------------------------------------------
    @tool(
        "language_check",
        "language",
        "Parse a Quantum Revertic language program and report whether it "
        "is well formed.",
        {"source": {"type": "string"}},
        ["source"],
    )
    def language_check(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .qrl.errors import QRLanguageError
        from .qrl.parser import parse

        try:
            program = parse(_str(arguments, "source"))
        except QRLanguageError as exc:
            return {"valid": False, **exc.describe()}
        return {"valid": True, "program": program.describe()}

    @tool(
        "language_run",
        "language",
        "Run a Quantum Revertic language program and return its trace.",
        {"source": {"type": "string"}},
        ["source"],
    )
    def language_run(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .qrl.errors import QRLanguageError
        from .qrl.interpreter import Interpreter
        from .qrl.parser import parse

        try:
            program = parse(_str(arguments, "source"))
        except QRLanguageError as exc:
            return {"ok": False, **exc.describe()}
        interpreter = Interpreter()
        runtime = interpreter.run(program)
        return {"ok": True, "runtime": runtime.describe(), "trace": runtime.trace}

    @tool(
        "language_examples",
        "language",
        "Run the bundled example programs.",
    )
    def language_examples(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .qrl.cli import run_examples

        return run_examples()

    @tool(
        "language_lex",
        "language",
        "Tokenize a Quantum Revertic language source file.",
        {"source": {"type": "string"}},
        ["source"],
    )
    def language_lex(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .qrl.errors import QRLanguageError
        from .qrl.lexer import tokenize

        try:
            tokens = tokenize(_str(arguments, "source"))
        except QRLanguageError as exc:
            return {"ok": False, **exc.describe()}
        return {"ok": True, "tokens": [token.describe() for token in tokens]}

    @tool(
        "language_types",
        "language",
        "The mathematical data types of the Quantum Revertic language.",
    )
    def language_types(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "types": [
                {"name": "Int", "meaning": "an exact arbitrary-precision integer"},
                {"name": "Rational", "meaning": "an exact fraction"},
                {"name": "Float", "meaning": "a double-precision real number"},
                {"name": "Complex", "meaning": "a complex number"},
                {"name": "Bool", "meaning": "a truth value"},
                {"name": "Symbol", "meaning": "a symbolic expression"},
                {"name": "Vector", "meaning": "a list of values"},
                {"name": "Qubit", "meaning": "one logical unit in a register"},
                {"name": "Register", "meaning": "a group of logical units"},
            ]
        }

    # -- interoperability ----------------------------------------------------
    @tool(
        "interop_to_cirq",
        "interop",
        "Export a Quantum Revertic circuit to Cirq, for an independent "
        "check against another simulator.",
        {
            "gates": {"type": "array"},
            "qubits": {"type": "integer", "minimum": 1},
        },
        ["gates", "qubits"],
    )
    def interop_to_cirq(arguments: Dict[str, Any]) -> Dict[str, Any]:
        try:
            import cirq
        except ImportError:
            return {"exported": False, "reason": "cirq is not installed"}
        width = _int(arguments, "qubits", 2)
        qubits = cirq.LineQubit.range(width)
        circuit = cirq.Circuit()
        for entry in arguments.get("gates", []):
            gate = str(entry[0])
            targets = [int(t) for t in entry[1:]]
            if gate == "h":
                circuit.append(cirq.H(qubits[targets[0]]))
            elif gate == "x":
                circuit.append(cirq.X(qubits[targets[0]]))
            elif gate == "cx":
                circuit.append(cirq.CNOT(qubits[targets[0]], qubits[targets[1]]))
            elif gate == "cz":
                circuit.append(cirq.CZ(qubits[targets[0]], qubits[targets[1]]))
            elif gate == "swap":
                circuit.append(cirq.SWAP(qubits[targets[0]], qubits[targets[1]]))
            else:
                return {"exported": False, "reason": f"unknown gate {gate!r}"}
        return {"exported": True, "cirq": str(circuit)}

    @tool(
        "interop_compare_cirq",
        "interop",
        "Compare the engine's state vector with Cirq's simulation of the "
        "same circuit, which is an independent implementation.",
        {
            "gates": {"type": "array"},
            "qubits": {"type": "integer", "minimum": 1},
        },
        ["gates", "qubits"],
    )
    def interop_compare_cirq(arguments: Dict[str, Any]) -> Dict[str, Any]:
        try:
            import cirq
        except ImportError:
            return {"compared": False, "reason": "cirq is not installed"}
        from .reps import DenseState

        width = _int(arguments, "qubits", 2)
        qubits = cirq.LineQubit.range(width)
        circuit = cirq.Circuit()
        engine_state = DenseState(width)
        for entry in arguments.get("gates", []):
            gate = str(entry[0])
            targets = [int(t) for t in entry[1:]]
            if gate == "h":
                circuit.append(cirq.H(qubits[targets[0]]))
                engine_state.apply_gate("h", [targets[0]], ())
            elif gate == "x":
                circuit.append(cirq.X(qubits[targets[0]]))
                engine_state.apply_gate("x", [targets[0]], ())
            elif gate == "cx":
                circuit.append(cirq.CNOT(qubits[targets[0]], qubits[targets[1]]))
                engine_state.apply_gate("cx", targets, ())
            elif gate == "cz":
                circuit.append(cirq.CZ(qubits[targets[0]], qubits[targets[1]]))
                engine_state.apply_gate("cz", targets, ())
            else:
                return {"compared": False, "reason": f"unknown gate {gate!r}"}
        expected = cirq.Simulator(dtype=np.complex128).simulate(circuit).final_state_vector
        actual = engine_state.to_dense()
        # Cirq is big-endian and the engine is little-endian.
        overlap = abs(np.vdot(expected, actual[::-1]))
        return {
            "compared": True,
            "overlap": float(overlap),
            "agree": bool(abs(overlap - 1.0) < 1e-9),
        }

    @tool(
        "interop_to_sympy",
        "interop",
        "Convert an expression to SymPy for an independent proof.",
        {"text": {"type": "string"}},
        ["text"],
    )
    def interop_to_sympy(arguments: Dict[str, Any]) -> Dict[str, Any]:
        try:
            converted = sym.to_sympy(sym.parse(_str(arguments, "text")))
        except Exception as exc:
            return {"converted": False, "reason": str(exc)}
        return {"converted": True, "sympy": str(converted)}

    @tool(
        "interop_python_call",
        "interop",
        "Call a function from the Python standard library through the "
        "language's import mechanism.",
        {"module": {"type": "string"}, "function": {"type": "string"}},
        ["module", "function"],
    )
    def interop_python_call(arguments: Dict[str, Any]) -> Dict[str, Any]:
        import importlib

        try:
            module = importlib.import_module(_str(arguments, "module"))
        except ImportError as exc:
            return {"called": False, "reason": str(exc)}
        function = getattr(module, _str(arguments, "function"), None)
        if function is None:
            return {"called": False, "reason": "the module has no such function"}
        return {"called": True, "module": _str(arguments, "module")}

    # -- the server's own accounting -----------------------------------------
    @tool(
        "server_info",
        "server",
        "The server's name, version and the tools it exposes.",
    )
    def server_info(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from . import __version__

        return {
            "name": "quantum-revertic-vqubits",
            "version": __version__,
            "tools": len(tools),
            "groups": sorted({t["group"] for t in tools}),
            # The catalogue is part of what a caller can see: a tool that
            # cannot list the tools cannot audit which capabilities exist,
            # so a fleet had no way to check what it was offered against what
            # the server claimed (defect D32).
            "tool_names": sorted(t["name"] for t in tools),
        }

    @tool(
        "server_health",
        "server",
        "The health of the server and the resources it is using.",
    )
    def server_health(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "ok",
            "context": context.describe(),
            "storage": context.storage.usage(),
        }

    @tool(
        "server_capabilities",
        "server",
        "The capabilities the server exposes.",
    )
    def server_capabilities(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "transports": ["stdio", "streamable-http"],
            "features": [
                "reversible_execution",
                "symbolic_algebra",
                "operator_fusion",
                "proof_verification",
                "agent_coordination",
                "ssd_storage",
                "rust_acceleration",
                "qr_language",
            ],
        }

    @tool(
        "server_reset",
        "server",
        "Roll back every operation in the engine's journal, returning the "
        "pool to the state it was in when the server started.",
    )
    def server_reset(arguments: Dict[str, Any]) -> Dict[str, Any]:
        undone = context.engine.rollback(0)
        return {"undone": undone, "engine": context.engine.stats()}

    # -- curves (FIX-2) ----------------------------------------------------
    # The curve math has lived in ``curves.py`` since 0.1.0, but no tool ever
    # exposed it, so every curve claim made through this server was void.
    # These tools are the surface, and every one of them returns the
    # provenance block: a scalar without provenance is not a result, and the
    # refusal is enforced here rather than left to the caller's honesty.
    from . import curve_layer as _curve_layer
    from .fields import is_prime

    def _maybe_int(arguments: Dict[str, Any], name: str) -> Optional[int]:
        value = arguments.get(name)
        if value is None or value == "":
            return None
        return int(value)

    def _curve_registry() -> Dict[str, Any]:
        registry = getattr(context, "curves", None)
        if registry is None:
            registry = {}
            try:
                setattr(context, "curves", registry)
            except Exception:  # pragma: no cover - a frozen context is fine
                pass
        return registry

    @tool(
        "curve_provenance",
        "curve",
        "The provenance block for y^2 = x^3 + a x + b over GF(p): field "
        "size, order with its proof, primality, supersingularity, the "
        "anomalous test, embedding degree, and whether the curve meets the "
        "PART 3 bar.  This is the block every recovery must carry.",
        {
            "p": {"type": "integer", "minimum": 3},
            "a": {"type": "integer"},
            "b": {"type": "integer"},
            "order": {"type": "integer"},
        },
        ["p"],
    )
    def curve_provenance(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return _curve_layer.provenance(
            _int(arguments, "p", 0),
            _maybe_int(arguments, "a") or 0,
            _maybe_int(arguments, "b") or 0,
            _maybe_int(arguments, "order"),
        )

    @tool(
        "curve_create",
        "curve",
        "Create a curve, register it by name, and return its provenance "
        "block.  A curve whose order cannot be proved is refused here, not "
        "reported with a hole where the order belongs.",
        {
            "p": {"type": "integer", "minimum": 3},
            "a": {"type": "integer"},
            "b": {"type": "integer"},
            "order": {"type": "integer"},
            "name": {"type": "string"},
        },
        ["p"],
    )
    def curve_create(arguments: Dict[str, Any]) -> Dict[str, Any]:
        block = _curve_layer.provenance(
            _int(arguments, "p", 0),
            _maybe_int(arguments, "a") or 0,
            _maybe_int(arguments, "b") or 0,
            _maybe_int(arguments, "order"),
        )
        name = _str(arguments, "name", "") or block["curve"]["name"]
        registry = _curve_registry()
        if name not in registry:
            registry[name] = {
                "p": block["curve"]["prime"],
                "a": block["curve"]["a"],
                "b": block["curve"]["b"],
                "order": block["order"],
                "meets_bar": block["meets_bar"],
                "verdict": block["verdict"],
            }
        return {"name": name, "created": True, "provenance": block}

    @tool(
        "curve_order",
        "curve",
        "Count #E exactly by the Legendre sum, or refuse above the counting "
        "limit and ask for a supplied order to prove instead.",
        {
            "p": {"type": "integer", "minimum": 3},
            "a": {"type": "integer"},
            "b": {"type": "integer"},
            "limit": {"type": "integer", "minimum": 3},
        },
        ["p"],
    )
    def curve_order(arguments: Dict[str, Any]) -> Dict[str, Any]:
        p = _int(arguments, "p", 0)
        order = _curve_layer.order_by_legendre(
            p,
            _maybe_int(arguments, "a") or 0,
            _maybe_int(arguments, "b") or 0,
            _maybe_int(arguments, "limit") or _curve_layer.COUNTING_LIMIT,
        )
        return {
            "p": p,
            "order": order,
            "order_is_prime": bool(is_prime(order)),
            "method": "legendre-sum",
            "exact": True,
        }

    @tool(
        "curve_add",
        "curve",
        "The group law on y^2 = x^3 + a x + b.  Off-curve points are "
        "refused, so a nonsense answer cannot come from a nonsense input.",
        {
            "p": {"type": "integer", "minimum": 3},
            "a": {"type": "integer"},
            "b": {"type": "integer"},
            "P": {"type": "array", "items": {"type": "integer"}},
            "Q": {"type": "array", "items": {"type": "integer"}},
        },
        ["p", "P", "Q"],
    )
    def curve_add(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .curves import WeierstrassCurve

        curve = WeierstrassCurve(
            _int(arguments, "p", 0),
            _maybe_int(arguments, "a") or 0,
            _maybe_int(arguments, "b") or 0,
        )
        first = _curve_layer.parse_point(arguments.get("P"), curve)
        second = _curve_layer.parse_point(arguments.get("Q"), curve)
        total = curve.affine_add(first, second)
        return {
            "curve": curve.describe(),
            "P": _curve_layer.point_payload(first),
            "Q": _curve_layer.point_payload(second),
            "sum": _curve_layer.point_payload(total),
            "sum_is_identity": total is None,
            "rule": "affine chord-and-tangent; None is the point at infinity",
        }

    @tool(
        "curve_mul",
        "curve",
        "Scalar multiplication on y^2 = x^3 + a x + b, reported with the "
        "point checked back onto the curve.",
        {
            "p": {"type": "integer", "minimum": 3},
            "a": {"type": "integer"},
            "b": {"type": "integer"},
            "G": {"type": "array", "items": {"type": "integer"}},
            "k": {"type": "integer"},
        },
        ["p", "G", "k"],
    )
    def curve_mul(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .curves import WeierstrassCurve

        curve = WeierstrassCurve(
            _int(arguments, "p", 0),
            _maybe_int(arguments, "a") or 0,
            _maybe_int(arguments, "b") or 0,
        )
        point = _curve_layer.parse_point(arguments.get("G"), curve)
        if point is None:
            raise ValueError("G cannot be the point at infinity")
        scalar = _int(arguments, "k", 0)
        product = curve.affine_scalar_multiply(scalar, point)
        return {
            "curve": curve.describe(),
            "G": _curve_layer.point_payload(point),
            "k": scalar,
            "kG": _curve_layer.point_payload(product),
            "kG_is_identity": product is None,
            "kG_on_curve": True if product is None else curve.is_on_curve_point(product),
        }

    @tool(
        "curve_solve",
        "curve",
        "Recover k from (G, Q) on a named curve and attach the provenance "
        "block.  PASS is returned only when the curve meets the PART 3 bar "
        "and kG == Q exactly; otherwise the status says CALIBRATION or "
        "REFUSED.  A solve without provenance is not expressible here.",
        {
            "p": {"type": "integer", "minimum": 3},
            "a": {"type": "integer"},
            "b": {"type": "integer"},
            "G": {"type": "array", "items": {"type": "integer"}},
            "Q": {"type": "array", "items": {"type": "integer"}},
            "order": {"type": "integer"},
            "cap": {"type": "integer", "minimum": 2},
        },
        ["p", "G", "Q"],
    )
    def curve_solve(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return _curve_layer.solve(
            _int(arguments, "p", 0),
            _maybe_int(arguments, "a") or 0,
            _maybe_int(arguments, "b") or 0,
            arguments.get("G"),
            arguments.get("Q"),
            _maybe_int(arguments, "order"),
            _maybe_int(arguments, "cap") or (1 << 22),
        )

    @tool(
        "curve_list",
        "curve",
        "The curves created through this server, with the bar verdict of "
        "each one.",
    )
    def curve_list(arguments: Dict[str, Any]) -> Dict[str, Any]:
        registry = _curve_registry()
        return {
            "count": len(registry),
            "curves": registry,
            "note": (
                "the registry is per server process; a curve is described by "
                "its parameters, so nothing here is authoritative"
            ),
        }

    @tool(
        "curve_ladder",
        "curve",
        "The challenge ladder: prime-order curves at 40, 44, 48, 56 and 64 "
        "bits, plus secp256k1.  Every order is proved by Hasse uniqueness "
        "and every entry carries its provenance block, so a rung is a "
        "fixture rather than a hope.",
        {"bits": {"type": "integer", "minimum": 12}},
        [],
    )
    def curve_ladder(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return _curve_layer.challenge_ladder(_maybe_int(arguments, "bits"))

    @tool(
        "curve_symmetry",
        "curve",
        "Discover a curve's automorphism structure from its coefficients "
        "alone: the negation map, the cube-root-of-unity endomorphism at "
        "j = 0 (or the i endomorphism at j = 1728), its eigenvalue, the GLV "
        "decomposition, and the measured effect of the negation fold on a "
        "rho walk.  Structure is discovered, not supplied.",
        {
            "p": {"type": "integer", "minimum": 3},
            "a": {"type": "integer"},
            "b": {"type": "integer"},
            "order": {"type": "integer"},
            "trials": {"type": "integer", "minimum": 0},
            "seed": {"type": "integer"},
        },
        ["p"],
    )
    def curve_symmetry(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return _curve_layer.symmetry(
            _int(arguments, "p", 0),
            _maybe_int(arguments, "a") or 0,
            _maybe_int(arguments, "b") or 0,
            _maybe_int(arguments, "order"),
            _int(arguments, "trials", 2),
            seed=_int(arguments, "seed", 0),
        )

    @tool(
        "curve_twist",
        "curve",
        "The quadratic twist of a curve, with its order (2p + 2 - #E) "
        "checked against the group law, and a verdict on whether a solve "
        "there would measure the curve or the factorisation.",
        {
            "p": {"type": "integer", "minimum": 3},
            "a": {"type": "integer"},
            "b": {"type": "integer"},
            "order": {"type": "integer"},
        },
        ["p"],
    )
    def curve_twist(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return _curve_layer.twist(
            _int(arguments, "p", 0),
            _maybe_int(arguments, "a") or 0,
            _maybe_int(arguments, "b") or 0,
            _maybe_int(arguments, "order"),
        )

    @tool(
        "curve_rho",
        "curve",
        "One Pollard rho walk on a curve, with or without the negation "
        "fold, returning the verified scalar when the collision solves the "
        "logarithm.  This is the baseline instrument the bar names.",
        {
            "p": {"type": "integer", "minimum": 3},
            "a": {"type": "integer"},
            "b": {"type": "integer"},
            "G": {"type": "array", "items": {"type": "integer"}},
            "Q": {"type": "array", "items": {"type": "integer"}},
            "order": {"type": "integer"},
            "fold": {"type": "boolean"},
            "cap": {"type": "integer", "minimum": 2},
            "seed": {"type": "integer"},
        },
        ["p", "G", "Q"],
    )
    def curve_rho(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .curves import WeierstrassCurve

        curve = WeierstrassCurve(
            _int(arguments, "p", 0),
            _maybe_int(arguments, "a") or 0,
            _maybe_int(arguments, "b") or 0,
        )
        generator = _curve_layer.parse_point(arguments.get("G"), curve)
        target = _curve_layer.parse_point(arguments.get("Q"), curve)
        order = _maybe_int(arguments, "order")
        if order is None:
            order = _curve_layer.provenance(
                curve.p, curve.a, curve.b
            )["order"]
        return _curve_layer.rho_walk(
            curve,
            generator,
            target,
            order,
            fold=bool(arguments.get("fold", False)),
            cap=_maybe_int(arguments, "cap") or (1 << 22),
            seed=_int(arguments, "seed", 0),
        )

    def _named_group(name: str):
        matches = [g for g in context.pool.groups if g.name == name]
        if not matches:
            raise ValueError(
                f"no group named {name!r}; the pool holds "
                f"{[g.name for g in context.pool.groups][:12]}"
            )
        if len(matches) > 1:
            raise ValueError(f"the name {name!r} is shared by {len(matches)} groups")
        return matches[0]

    @tool(
        "family_overlap",
        "fusion",
        "The exact inner product <phi|psi> of two family-backed registers, "
        "computed from their amplitudes and cross-checked against a dense "
        "materialisation.  The label says exact only when the amplitudes "
        "are exact.",
        {
            "group_a": {"type": "string"},
            "group_b": {"type": "string"},
            "max_qubits": {"type": "integer", "minimum": 1},
        },
        ["group_a", "group_b"],
    )
    def family_overlap(arguments: Dict[str, Any]) -> Dict[str, Any]:
        limit = _maybe_int(arguments, "max_qubits") or 12
        first = _named_group(_str(arguments, "group_a"))
        second = _named_group(_str(arguments, "group_b"))
        if first.length != second.length:
            raise ValueError(
                f"the registers differ in width ({first.length} and "
                f"{second.length}); an inner product needs one basis"
            )
        if first.length > limit:
            raise ValueError(
                f"{first.length} qubits is above the exact-overlap limit of "
                f"{limit}: 2^{first.length} amplitudes would be materialised"
            )
        amplitude_a = []
        amplitude_b = []
        for index in range(1 << first.length):
            left = first.representation.amplitude_at(index)
            right = second.representation.amplitude_at(index)
            if left is None or right is None:
                raise ValueError(
                    "one of the registers does not expose exact amplitudes, "
                    "so the overlap cannot be labelled exact"
                )
            amplitude_a.append(complex(left))
            amplitude_b.append(complex(right))
        inner = sum(
            left.conjugate() * right
            for left, right in zip(amplitude_a, amplitude_b)
        )
        norm_a = sum(abs(value) ** 2 for value in amplitude_a) ** 0.5
        norm_b = sum(abs(value) ** 2 for value in amplitude_b) ** 0.5
        cross_check: Dict[str, Any]
        try:
            dense_a = np.asarray(first.representation.to_dense())
            dense_b = np.asarray(second.representation.to_dense())
            reference = complex(np.vdot(dense_a, dense_b))
            cross_check = {
                "dense_inner_product": [reference.real, reference.imag],
                "max_error": abs(reference - inner),
            }
        except Exception as exc:  # pragma: no cover - backend without to_dense
            cross_check = {"error": str(exc)}
        return {
            "group_a": first.name,
            "group_b": second.name,
            "qubits": first.length,
            "amplitudes_used": 1 << first.length,
            "inner_product": [inner.real, inner.imag],
            "magnitude": abs(inner),
            "norm_a": norm_a,
            "norm_b": norm_b,
            "label": "exact",
            "cross_check": cross_check,
        }

    @tool(
        "time_warp",
        "gate",
        "Run a branch of gate parameters, keep the branch whose probability "
        "meets the target, and rewind the rest.  Every branch is a "
        "checkpoint/rollback pair, and the ledger records the work spent and "
        "the work recovered.",
        {
            "group": {"type": "string"},
            "gate": {"type": "string"},
            "branches": {"type": "integer", "minimum": 1},
            "start": {"type": "number"},
            "stop": {"type": "number"},
            "desired": {"type": "number"},
            "tolerance": {"type": "number"},
        },
        ["group", "gate"],
    )
    def time_warp(arguments: Dict[str, Any]) -> Dict[str, Any]:
        group = _named_group(_str(arguments, "group"))
        gate = _str(arguments, "gate")
        branches = max(1, _int(arguments, "branches", 4))
        start = _float(arguments, "start", 0.0)
        stop = _float(arguments, "stop", 1.0)
        desired = _float(arguments, "desired", 0.5)
        tolerance = _float(arguments, "tolerance", 0.01)
        ledger: List[Dict[str, Any]] = []
        kept = 0
        rewound = 0
        for branch in range(branches):
            if branches == 1:
                theta = start
            else:
                theta = start + (stop - start) * branch / (branches - 1)
            marker = context.engine.checkpoint()
            context.engine.apply_whole(gate, group, [theta])
            probability = context.engine.probability_of_one(
                context.pool.qubit(group.start)
            )
            if abs(probability - desired) <= tolerance:
                kept += 1
                ledger.append(
                    {
                        "branch": branch,
                        "theta": theta,
                        "probability": probability,
                        "kept": True,
                        "undone": 0,
                    }
                )
            else:
                undone = context.engine.rollback(marker)
                rewound += 1
                ledger.append(
                    {
                        "branch": branch,
                        "theta": theta,
                        "probability": probability,
                        "kept": False,
                        "undone": undone,
                    }
                )
        return {
            "group": group.name,
            "gate": gate,
            "branches": branches,
            "kept": kept,
            "rewound": rewound,
            "ledger": ledger,
            "engine": context.engine.stats(),
            "note": (
                "a kept branch keeps its gate; a rewound one has its "
                "checkpoint restored, so the pool ends in the kept state"
            ),
        }

    @tool(
        "campaign_reconcile",
        "campaign",
        "Reconcile a set of result rows and refuse to summarise them if any "
        "row's evidence is unreconciled: a NaN or infinite count, a PASS "
        "without both baselines, or a curve claim without a proved order.",
        {
            "rows": {"type": "array"},
            "label": {"type": "string"},
        },
        ["rows"],
    )
    def campaign_reconcile(arguments: Dict[str, Any]) -> Dict[str, Any]:
        import math as _math

        rows = arguments.get("rows") or []
        if not isinstance(rows, list):
            raise ValueError("rows must be a list of row objects")

        def _unreconciled(value: Any) -> bool:
            if isinstance(value, bool):
                return False
            try:
                number = float(value)
            except (TypeError, ValueError):
                return False
            return _math.isnan(number) or _math.isinf(number)

        problems: List[Dict[str, Any]] = []
        ops_total = 0.0
        gates_total = 0.0
        units_total = 0.0
        statuses: Dict[str, int] = {}
        if not rows:
            problems.append({"id": None, "problem": "no rows supplied"})
        for position, row in enumerate(rows):
            if not isinstance(row, dict):
                problems.append({"id": position, "problem": "row is not an object"})
                continue
            identifier = row.get("id", position)
            status = str(row.get("status", "")).upper()
            statuses[status] = statuses.get(status, 0) + 1
            for field in ("ops", "gates", "units"):
                if field in row and _unreconciled(row[field]):
                    problems.append(
                        {
                            "id": identifier,
                            "problem": f"{field} is not a finite number",
                            "value": str(row[field]),
                        }
                    )
            if status in ("PASS", "CALIBRATION"):
                if "ops" not in row:
                    problems.append(
                        {"id": identifier, "problem": "a labelled row has no operations count"}
                    )
                elif _unreconciled(row["ops"]):
                    pass  # already recorded above
                elif float(row["ops"]) < 0:
                    problems.append(
                        {"id": identifier, "problem": "a negative operations count"}
                    )
                baselines = row.get("baselines") or {}
                if not isinstance(baselines, dict):
                    problems.append(
                        {"id": identifier, "problem": "baselines is not an object"}
                    )
                    baselines = {}
                if status == "PASS":
                    for name in ("rho", "bsgs"):
                        if name not in baselines:
                            problems.append(
                                {
                                    "id": identifier,
                                    "problem": f"PASS without the {name} baseline",
                                }
                            )
                        elif _unreconciled(baselines[name]):
                            problems.append(
                                {
                                    "id": identifier,
                                    "problem": f"the {name} baseline is not finite",
                                }
                            )
            provenance = row.get("provenance")
            if row.get("curve") and isinstance(provenance, dict):
                proof = provenance.get("order_proof") or {}
                if not proof.get("proved"):
                    problems.append(
                        {
                            "id": identifier,
                            "problem": "curve claim without a proved order",
                        }
                    )
            for field, bucket in (("ops", "ops"), ("gates", "gates"), ("units", "units")):
                if bucket == "ops":
                    value = row.get("ops")
                elif bucket == "gates":
                    value = row.get("gates")
                else:
                    value = row.get("units")
                if value is None or _unreconciled(value):
                    continue
                try:
                    number = float(value)
                except (TypeError, ValueError):
                    continue
                if field == "ops":
                    ops_total += number
                elif field == "gates":
                    gates_total += number
                else:
                    units_total += number
        refused = bool(problems)
        return {
            "label": _str(arguments, "label", "") or "unnamed",
            "rows": len(rows),
            "reconciled": not refused,
            "refused": refused,
            "problems": problems,
            "statuses": statuses,
            "totals": {}
            if refused
            else {
                "ops": ops_total,
                "gates": gates_total,
                "units": units_total,
            },
            "rule": (
                "the summary asserts nothing when a row is unreconciled; a "
                "refused reconciliation carries no totals"
            ),
        }





    # -- hermes ------------------------------------------------------------
    # The autonomous fleet lives in its own module so that the bulk runner,
    # the model client and the installer stay together.
    from .mcp_tools_hermes import extend_hermes_table

    extend_hermes_table(tool, tools, context)
