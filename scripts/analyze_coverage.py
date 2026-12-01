import json
import sys

path = sys.argv[1] if len(sys.argv) > 1 else 'reports/tests/coverage_final.json'
with open(path, 'r') as f:
    cov = json.load(f)

totals = cov['totals']
stmts = totals['num_statements']
missed_stmts = totals['missing_lines']
branches = totals['num_branches']
part_branches = totals['num_partial_branches']
missed_branches = totals.get('missing_branches', 0)

stmt_cov = (stmts - missed_stmts) / stmts * 100 if stmts else 0
branch_cov = (branches - missed_branches) / branches * 100 if branches else 0
combined_cov = totals['percent_covered']

print(f"Total Statements: {stmts}, Missing: {missed_stmts}, Stmt Cov: {stmt_cov:.2f}%")
print(f"Total Branches: {branches}, Partial: {part_branches}, Missed Branches: {missed_branches}, Branch Cov: {branch_cov:.2f}%")
print(f"Combined Coverage: {combined_cov:.2f}%")

print("\nPer-module breakdown:")
for fname, data in sorted(cov['files'].items()):
    s = data['summary']
    f_stmt = (s['num_statements'] - s['missing_lines']) / s['num_statements'] * 100 if s['num_statements'] else 100
    f_br = (s['num_branches'] - s['missing_branches']) / s['num_branches'] * 100 if s['num_branches'] else 100
    print(f"{fname:<55} | Stmt: {f_stmt:5.1f}% | Branch: {f_br:5.1f}% | Comb: {s['percent_covered']:5.1f}%")
