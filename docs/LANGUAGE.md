# The Quantum Revertic programming language

**Source format:** `.qrv`
**Implementation:** `vqubits/qrl/`
**Reference interpreter:** `python -m vqubits qrv run program.qrv`

---

## 1. Why a language

The engine's API is a Python API.  That is convenient for a human and
awkward for an agent: every call costs an API call, every state has to be
carried across the boundary, and the intent is spread over many calls.  A
language lets an agent state its intent once, in a form that is
*declarative*, *auditable* and *replayable*.

The language is small on purpose.  It has no classes, no loops with
arbitrary conditions beyond a bounded `while`, no exception handling and no
dynamic dispatch.  Every construct maps onto something the engine can
journal, undo and account for.

---

## 2. Lexical structure

### 2.1 Comments

```qrv
// A comment runs to the end of the line.
```

### 2.2 Literals

| Kind | Syntax | Value |
| --- | --- | --- |
| Integer | `42` | exact, arbitrary precision |
| Rational | `3/4` | exact, held as a `Fraction` |
| Float | `3.5` | double precision |
| String | `"text"` | UTF-8 text |
| Boolean | `true`, `false` | a truth value |

A rational is recognised by the lexer: `3/4` is one token, while `3 / 4` is
an integer divided by an integer, which yields a rational at run time.

### 2.3 Identifiers and keywords

Identifiers start with a letter or an underscore and continue with letters,
digits or underscores.

The reserved words are:

```
fn  return  let  const  register  qubit  gate  measure  fuse  agent
program  if  else  for  in  while  true  false  and  or  not  import
as  from  reversible
```

### 2.4 Operators

```
->  ==  !=  <=  >=  &&  ||  +  -  *  /  %  ^  =  <  >
(  )  {  }  [  ]  ,  ;  :  .  @  #
```

---

## 3. Grammar

The grammar is written in EBNF.  A `program` is a sequence of statements.

```ebnf
program      = { statement } ;

statement    = register_decl
             | gate_stmt
             | measure_stmt
             | let_stmt
             | return_stmt
             | function_def
             | fusion_stmt
             | agent_stmt
             | if_stmt
             | for_stmt
             | while_stmt
             | import_stmt
             | expression_stmt ;

register_decl = "register" identifier ":" type "=" integer
                { "kind" string | "symbol" string } ";" ;

gate_stmt     = "gate" gate_name "(" [ expression { "," expression } ] ")"
                [ "[" [ expression { "," expression } ] "]" ] ";" ;

measure_stmt  = "measure" "(" [ expression { "," expression } ] ")" ";" ;

let_stmt      = ( "let" | "const" ) identifier "=" expression ";" ;

return_stmt   = "return" [ expression ] ";" ;

function_def  = [ "reversible" ] "fn" identifier "(" params ")"
                [ "->" type ] block ;

fusion_stmt   = "fuse" identifier "," identifier
                [ "as" identifier ] [ "reversible" | "irreversible" ] ";" ;

agent_stmt    = "agent" identifier
                "{" { "on" expression | "step" string } "}" ";" ;

if_stmt       = "if" expression block [ "else" block ] ;
for_stmt      = "for" identifier "in" expression block ;
while_stmt    = "while" expression block ;
import_stmt   = "import" dotted_name [ "as" identifier ] ";" ;

block         = "{" { statement } "}" ;

expression_stmt = expression ";" ;
```

### 3.1 Expressions

Precedence, from loosest to tightest:

| Level | Operators | Associativity |
| --- | --- | --- |
| 1 | `or` | left |
| 2 | `and` | left |
| 3 | `==` `!=` `<` `>` `<=` `>=` | left |
| 4 | `+` `-` | left |
| 5 | `*` `/` `%` | left |
| 6 | `^` | right |
| 7 | `-` `+` `not` (prefix) | right |
| 8 | call, index, member | left |

A call is `primary "(" [ expression { "," expression } ] ")"`.  An index is
`primary "[" expression "]"`.  A member is `primary "." identifier`.

---

## 4. Types

| Type | Meaning | Notes |
| --- | --- | --- |
| `Int` | exact integer | arbitrary precision |
| `Rational` | exact fraction | the result of `Int / Int` |
| `Float` | double precision | |
| `Complex` | complex number | `complex(re, im)` |
| `Bool` | truth value | |
| `String` | text | |
| `Symbol` | a symbolic expression | `sym("x^2 + 1")` |
| `Vector` | a list of values | `vector(1, 2, 3)` |
| `Qubit` | one logical unit | `register[0]` |
| `Register` | a group of logical units | |

### 4.1 Promotion

Arithmetic widens rather than truncates:

* `Int` with `Int` gives `Int`, except for division, which gives
  `Rational`;
* `Rational` with `Float` gives `Float`;
* `Float` with `Float` gives `Float`;
* a `Complex` operand requires both operands to be `Complex`, because
  silently dropping an imaginary part would be a lie.

### 4.2 Builtins

| Call | Meaning |
| --- | --- |
| `vector(a, b, ...)` | a vector of values |
| `sym("text")` | a symbolic expression parsed from text |
| `sym(a, b, ...)` | the sum of the arguments as an expression |
| `complex(re, im)` | a complex number |
| `len(v)` | the length of a vector |

---

## 5. Statements

### 5.1 Registers

```qrv
register q: Int = 4 kind "dense";
```

`kind` names the representation:

| Kind | Memory | Exact for |
| --- | --- | --- |
| `dense` | `2**n` | any state, up to 24 qubits |
| `product` | `O(n)` | separable states |
| `uniform_product` | `O(1)` | separable states that agree |
| `ghz_family` | `O(1)` | `(|0..0> + e^{i phi} |1..1>)/sqrt(2)` |
| `bell_pair_family` | `O(1)` | a product of Bell pairs |
| `stabilizer` | `O(n^2)` | Clifford circuits, up to 4096 qubits |
| `symbolic` | `O(params)` | families of amplitudes |

A register may be used as a whole: `gate x(g)` applies the gate to every
qubit in the register.  This is what the structured backends require --
the GHZ family accepts a gate only when it is applied to the whole
register.

### 5.2 Gates

```qrv
gate h(q[0]);
gate cx(q[0], q[1]);
gate rx(q[0], 0.7853981633974483);
gate measure(q[0]);
```

A gate applied to one qubit of a structured register may be refused by the
engine.  That refusal is a property of the mathematics, not a bug, and the
program should report it rather than work around it.

### 5.3 Functions

```qrv
fn double(x: Int) -> Int {
    return x * 2;
}

reversible fn flip(r: Qubit) -> Int {
    gate x(r);
    return 0;
}
```

A `reversible` function restores the state of the units it touched when it
returns, so calling it leaves no trace.  This is the language's hook into
the engine's journal.

### 5.4 Fusion

```qrv
fuse scale, shift as scale_then_shift;
```

The composite is verified for equivalence and reversibility before it is
installed.  A composite that fails either check is not installed, and the
trace says which check failed.

### 5.5 Agent programs

```qrv
agent Metis {
    on q[0]
    step "h"
    step "cx"
}
```

Attaching a program to a unit is a *classical* operation: it changes no
quantum state, and the trace records it with `quantum: false`.

### 5.6 Imports

```qrv
import math;
let root = math.sqrt(16.0);
```

An import brings a Python module into scope.  Only modules that are
already installed can be imported; the language does not install anything.

---

## 6. Execution semantics

1. **A program runs against an explicit state.**  The interpreter owns a
   pool and an engine; nothing is global.
2. **Every operation is journalled.**  Gates, measurements and fusions are
   recorded, so a program can be rolled back to any checkpoint.
3. **A measurement redraws the same branch after a rollback.**  The
   generator's cursor is restored along with the state.
4. **A register declaration allocates.**  The units belong to the pool for
   the rest of the session.
5. **Loops are bounded.**  A `while` loop is capped at 100,000 iterations
   and raises a `QRLanguageError` when it exceeds the cap.

---

## 7. Error handling

Every diagnostic carries a source position:

```json
{
  "error": "the argument 'bogus' is not accepted by this tool",
  "location": {"line": 9, "column": 18, "filename": "program.qrv"}
}
```

The error classes are:

| Error | Raised when |
| --- | --- |
| `QRLanguageError` | a syntax or run-time error |
| `UnsupportedOperation` | the engine cannot honour the operation |
| `RepresentationMismatch` | two units live in incompatible representations |
| `SandboxViolation` | a sandbox policy was broken |
| `QuotaExceeded` | a resource budget was exhausted |

---

## 8. Interoperability

### 8.1 With Python

`import` brings a module into scope, and `math.sqrt(2.0)` works as it
would in Python.

### 8.2 With Cirq

The MCP server exports a circuit to Cirq and compares the engine's state
with Cirq's simulation of the same circuit.  The comparison is a real
cross-check between two independent implementations, and it is reported as
an overlap rather than as a boolean.

---

## 9. Example programs

The `examples/` directory holds five programs:

| File | Shows |
| --- | --- |
| `bell.qrv` | a Bell pair and its measurement |
| `ghz.qrv` | a structured register driven as one unit |
| `arithmetic.qrv` | exact rationals, symbolic expressions and an import |
| `functions.qrv` | user-defined and reversible functions |
| `agents.qrv` | an agent attaching its program to a unit |

Run them all with:

```
python -m vqubits qrv examples
```

---

## 10. The grammar in one page

```
program      := statement*

statement    := "register" name ":" type "=" int [ "kind" string ] ";"
             | "gate" name "(" targets ")" [ "[" params "]" ] ";"
             | "measure" "(" targets ")" ";"
             | "let" name "=" expr ";"
             | "const" name "=" expr ";"
             | "return" expr ";"
             | [ "reversible" ] "fn" name "(" params ")" [ "->" type ] block
             | "fuse" name "," name [ "as" name ] ";"
             | "agent" name "{" ( "on" expr | "step" string )* "}" ";"
             | "if" expr block [ "else" block ]
             | "for" name "in" expr block
             | "while" expr block
             | "import" name [ "as" name ] ";"
             | expr ";"

expr         := or_expr
or_expr      := and_expr { ("or" | "||") and_expr }
and_expr     := cmp_expr { ("and" | "&&") cmp_expr }
cmp_expr     := add_expr { ("==" | "!=" | "<" | ">" | "<=" | ">=") add_expr }
add_expr     := mul_expr { ("+" | "-") mul_expr }
mul_expr     := pow_expr { ("*" | "/" | "%") pow_expr }
pow_expr     := unary_expr { "^" pow_expr }
unary_expr   := ("-" | "+" | "not") unary_expr | postfix_expr
postfix_expr := primary { "(" args ")" | "[" expr "]" | "." name }
primary      := int | rational | float | string | "true" | "false"
             | identifier | "(" expr ")" | "[" [ expr { "," expr } ] "]"
```