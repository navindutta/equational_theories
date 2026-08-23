#!/usr/bin/env python3
import sys
import json

def generate_lean_file(size, table, positive_eqs, negative_eqs):
    # Convert table to compressed string format
    table_str = json.dumps(table).replace(" ", "")
    
    template = f"""import Mathlib.Data.Finite.Prod
import equational_theories.Equations.All
import equational_theories.FactsSyntax
import equational_theories.MemoFinOp
import equational_theories.DecideBang

/-!
This file is generated from the following operator table:
{table_str}
-/

set_option linter.unusedVariables false

/-! The magma definition -/
@[implicit_reducible]
def «Z3Generated {table_str}» : Magma (Fin {size}) where
  op := finOpTable "{table_str}"

/-! The facts -/
@[equational_result]
theorem «Facts from Z3Generated {table_str}» :
  ∃ (G : Type) (_ : Magma G) (_: Finite G), Facts G {positive_eqs} {negative_eqs} :=
    ⟨Fin {size}, «Z3Generated {table_str}», Finite.of_fintype _, by decideFin!⟩
"""
    return template

if __name__ == "__main__":
    # Test block
    test_json = '{"status": "success", "size": 2, "table": [[1, 0], [0, 0]]}'
    data = json.loads(test_json)
    
    # Let's say Eq 1 is positive and Eq 2 is negative
    lean_code = generate_lean_file(data["size"], data["table"], "[1]", "[2]")
    print(lean_code)
