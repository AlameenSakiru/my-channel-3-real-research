"""Assemble REPORT.md from research/REPORT.template.md and the tables in results/report_tables/.
{{name}} inserts a whole table; {{name:20}} inserts its first 20 rows."""
import os, re
ROOT = os.path.join(os.path.dirname(__file__), "..")
T = os.path.join(ROOT, "results", "report_tables")
src = open(os.path.join(ROOT, "research", "REPORT.template.md")).read()
def sub(m):
    name, _, k = m.group(1).partition(":")
    lines = open(os.path.join(T, name + ".md")).read().rstrip("\n").split("\n")
    return "\n".join(lines[: 2 + int(k)] if k else lines)
out = re.sub(r"\{\{([a-z0-9_:]+)\}\}", sub, src)
assert "{{" not in out
open(os.path.join(ROOT, "REPORT.md"), "w").write(out)
print("REPORT.md", len(out), "chars", out.count("\n"), "lines")
