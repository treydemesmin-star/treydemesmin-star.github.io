"""Run after build_and_test.cmd. Python 3 standard library only."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
exe = root / "build/CoursePlanner.exe"
def run(commands):
    p = subprocess.run([str(exe)], input=commands, text=True, capture_output=True,
                       cwd=root, timeout=10)
    assert p.returncode == 0, p.stderr
    return p.stdout + p.stderr

output = run("1\ndata/sample_courses.csv\n2\n3\ncs300\n4\n9\n")
assert "5 courses were loaded" in output
assert "CS300, Algorithms" in output
assert "CS200, Data Structures; MAT200, Discrete Mathematics" in output
order = output.split("Prerequisite order (course availability and credits excluded):\n")[1].splitlines()[:5]
assert set(order) == {"CS100","CS200","MAT200","CS300","CS400"}
for a,b in [("CS100","CS200"),("CS200","CS300"),("MAT200","CS300"),("CS300","CS400")]:
    assert order.index(a) < order.index(b)
print("PASS normal menu load, alphabetic list, case-insensitive lookup and prerequisite ordering")
output = run("1\ndata/cycle_courses.csv\n4\n9\n")
assert "Cycle detected" in output and "Prerequisite order (" not in output
print("PASS cycle with independent and blocked courses produces no partial order")
with tempfile.TemporaryDirectory() as tmp:
    for label, data in [
        ("duplicate ID","A,A\na,Other\n"),("duplicate edge","A,A\nB,B,A,A\n"),
        ("missing reference","A,A,Z\n"),("self reference","A,A,A\n"),
        ("empty file",""),("missing title","A,\n"),("malformed row","A\n")
    ]:
        path = Path(tmp)/"bad.csv"
        path.write_text(data)
        output = run(f"1\ndata/sample_courses.csv\n1\n{path}\n3\nCS300\n4\n9\n")
        assert "Error" in output and "CS300, Algorithms" in output
        assert "Prerequisite order (" in output
        print(f"PASS {label} rejected and previously loaded catalog preserved")
    path=Path(tmp)/"valid.csv"
    path.write_text("\ufeff a , Alpha,\n\n b , Beta, a,\n",encoding="utf-8")
    output=run(f'1\n"{path}"\n4\n9\n')
    assert "2 courses were loaded" in output and "\nA\nB\n" in output
    print("PASS BOM, whitespace, lowercase IDs, blank lines, trailing fields and quoted path")
output=run("4\ninvalid\n1\nmissing_file_499.csv\n9\n")
assert "Load course data" in output and "not a valid option" in output and "could not be opened" in output
print("PASS unloaded ordering, invalid menu and missing file handling")
print("PASS 11 integration scenarios")
