#!/usr/bin/env python3
import sys
import json
import argparse
import z3

def parse_expr(expr_str, f_func, vars_dict):
    """
    Recursively parses an expression string like 'x' or 'x ◇ (y ◇ z)'
    and returns a Z3 expression.
    """
    expr_str = expr_str.strip()
    # Remove outer parentheses if they enclose the entire expression
    while expr_str.startswith('(') and expr_str.endswith(')'):
        # Check if they actually match
        depth = 0
        match = True
        for i, char in enumerate(expr_str):
            if char == '(': depth += 1
            elif char == ')': depth -= 1
            if depth == 0 and i < len(expr_str) - 1:
                match = False
                break
        if match:
            expr_str = expr_str[1:-1].strip()
        else:
            break

    # Find the main operator (outside parentheses)
    depth = 0
    for i in range(len(expr_str)-1, -1, -1):
        if expr_str[i] == ')': depth += 1
        elif expr_str[i] == '(': depth -= 1
        elif expr_str[i] == '◇' and depth == 0:
            left_str = expr_str[:i]
            right_str = expr_str[i+1:]
            left_z3 = parse_expr(left_str, f_func, vars_dict)
            right_z3 = parse_expr(right_str, f_func, vars_dict)
            return f_func(left_z3, right_z3)
            
    # If no operator found, it must be a variable
    if expr_str in vars_dict:
        return vars_dict[expr_str]
    raise ValueError(f"Failed to parse expression: {expr_str}")

def parse_equation(eq_str, f_func, vars_dict):
    """Parses an equation like 'x ◇ y = y ◇ x' into a Z3 equality."""
    parts = eq_str.split('=')
    if len(parts) != 2:
        raise ValueError(f"Invalid equation format: {eq_str}")
    left = parse_expr(parts[0], f_func, vars_dict)
    right = parse_expr(parts[1], f_func, vars_dict)
    return left == right

def find_counterexample(eq_given, eq_refuted, max_size=5, timeout_sec=30):
    z3.set_param('smt.random_seed', 42)
    
    for size in range(2, max_size + 1):
        s = z3.Solver()
        s.set("timeout", timeout_sec * 1000)
        
        Domain = z3.IntSort()
        f = z3.Function('f', Domain, Domain, Domain)
        
        # Define all possible variables
        var_names = ['x', 'y', 'z', 'w', 'v', 'u']
        z3_vars = {name: z3.Int(name) for name in var_names}
        var_list = list(z3_vars.values())
        
        # Domain bounds constraint
        bounds = []
        for v in var_list:
            bounds.append(z3.And(v >= 0, v < size))
        domain_bounds = z3.And(bounds)
        
        # Closure constraint
        # forall x, y: f(x, y) in [0, size-1]
        x, y = z3_vars['x'], z3_vars['y']
        s.add(z3.ForAll([x, y], 
            z3.Implies(
                z3.And(x >= 0, x < size, y >= 0, y < size),
                z3.And(f(x, y) >= 0, f(x, y) < size)
            )
        ))
        
        # Parse equations
        try:
            given_z3 = parse_equation(eq_given, f, z3_vars)
            refuted_z3 = parse_equation(eq_refuted, f, z3_vars)
        except Exception as e:
            return {"status": "error", "message": str(e)}
            
        # Add the 'Given' equation constraint (must hold for ALL elements)
        s.add(z3.ForAll(var_list, 
            z3.Implies(domain_bounds, given_z3)
        ))
        
        # Add the 'Refuted' equation constraint (must fail for AT LEAST ONE combination)
        s.add(z3.Exists(var_list,
            z3.And(domain_bounds, z3.Not(refuted_z3))
        ))
        
        result = s.check()
        
        if result == z3.sat:
            m = s.model()
            table = []
            for i in range(size):
                row = []
                for j in range(size):
                    val = m.eval(f(i, j)).as_long()
                    row.append(val)
                table.append(row)
                
            return {
                "status": "success",
                "size": size,
                "table": table
            }
        elif result == z3.unknown:
            return {"status": "timeout", "size": size}
            
    return {"status": "exhausted", "max_size": max_size}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Find finite Magma counterexamples using Z3.")
    parser.add_argument('--given', type=str, required=True, help="The equation that must hold (e.g. 'x ◇ y = y ◇ x')")
    parser.add_argument('--refuted', type=str, required=True, help="The equation that must fail (e.g. 'x ◇ (y ◇ z) = (x ◇ y) ◇ z')")
    parser.add_argument('--max_size', type=int, default=5, help="Maximum Magma size to search")
    parser.add_argument('--timeout', type=int, default=30, help="Timeout in seconds per size")
    
    args = parser.parse_args()
    
    res = find_counterexample(args.given, args.refuted, args.max_size, args.timeout)
    print(json.dumps(res, indent=2))
