"""Check the original local stock fixtures. Never takes external source files."""

from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


PROBE = """
using Microsoft.Extensions.Logging;

int display = 0, fields = 0;
int[] values = [0, 2, 9, int.MaxValue];
foreach (int limit in values)
foreach (int used in values)
{
    var sink = new Sink();
    Stock.Report(sink, limit, used);
    if (sink.Text == $"Used {used} of {limit}") display++;
    if (Equals(sink.Fields["Used"], used) && Equals(sink.Fields["Limit"], limit)) fields++;
}
Console.WriteLine($"Display {display}/16, fields {fields}/16");
"""


def main():
    lab = runpy.run_path(str(Path(__file__).with_name("fields_lab.py")))
    for case, expected in [(1, 4), (2, 16)]:
        with tempfile.TemporaryDirectory(prefix="Fields matrix ") as folder:
            root = Path(folder)
            trial = lab["create_trial"](root, case)
            project = Path(trial["project"])
            source = project / "Program.cs"
            sink = source.read_text(encoding="utf-8").split("sealed class Sink", 1)[1]
            source.write_text(PROBE + "\nsealed class Sink" + sink, encoding="utf-8")
            output = subprocess.check_output(
                [sys.executable, "-I", str(root / "check.py")], cwd=project, text=True, timeout=100,
            )
            result = output.strip().splitlines()[-1]
            print(f"Case {case} | {result}")
            if result != f"Display 16/16, fields {expected}/16":
                raise SystemExit("Unexpected binding behavior")


if __name__ == "__main__":
    main()
