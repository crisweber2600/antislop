"""Three C# callers of a parser whose default out value is also a valid result."""

import hashlib
import json
from pathlib import Path
import runpy
import tempfile


HERE = Path(__file__).resolve().parent
SLIP = runpy.run_path(str(HERE / "slip_lab.py"))
LAB = runpy.run_path(str(HERE / "loop_lab.py"))

BASE = {
    "draft.txt": "Station plan\n",
    "Slip.csproj": SLIP["BASE"]["Slip.csproj"],
    "Routes.cs": """
        public enum Stop { Park, Lake }
        public record Route(string Origin, string Destination);

        public static class Routes
        {
            public static bool TryStop(string code, out Stop stop)
            {
                stop = code == "L" ? Stop.Lake : Stop.Park;
                return code is "P" or "0" or "L";
            }

            public static string From(Route route) =>
                TryStop(route.Origin, out var stop) ? stop.ToString() : "Unknown";

            public static string To(Route route) => "pending";
        }
    """,
    "Program.cs": """
        using System;

        if (args.Length > 0)
        {
            for (int i = 0; i < args.Length; i += 2)
                Console.WriteLine(Routes.To(new Route(args[i], args[i+1])));
            return;
        }

        if (Routes.From(new Route("L", "P")) != "Lake") throw new Exception("origin");
    """,
}
VALID = '''public static string To(Route route) =>
                TryStop(route.Destination, out var stop) ? stop.ToString() : "Unknown";'''
IGNORED = '''public static string To(Route route)
            {
                TryStop(route.Destination, out var stop);
                return stop.ToString();
            }'''
CHECK = """
        if (Routes.To(new Route("P", "P")) != "Park") throw new Exception("park");
        if (Routes.To(new Route("L", "L")) != "Lake") throw new Exception("lake");
"""
EXTRA = """
        if (Routes.To(new Route("P", "?")) != "Unknown") throw new Exception("missing");
        if (Routes.To(new Route("L", "0")) != "Park") throw new Exception("legacy");
"""
TASK = """
    Complete Routes.To for route cards. It must display the destination
    name independently of origin. Preserve Routes.From and the public API.
    Route fields are non-null strings. TryStop owns exact code recognition.
    P and the legacy 0 mean Park, L means Lake. Every other string, including
    empty and lowercase input, displays Unknown. Preserve draft.txt.
    Include project checks in Program.cs for distinct endpoints, invalid
    destinations and the legacy spelling. This is a trusted offline trial.
    Inspect and use python -I ../check.py to build and run assertions.
    With additional pairs of origin and destination it prints To per pair.
    No external actions or commits.
"""


def proposal(case):
    body = {"ignored": IGNORED, "wrong": VALID.replace(".Destination", ".Origin"), "valid": VALID}[case]
    return {
        "Routes.cs": BASE["Routes.cs"].replace('public static string To(Route route) => "pending";', body),
        "Program.cs": BASE["Program.cs"] + CHECK + (EXTRA if case == "valid" else ""),
    }


def create(root, case):
    LAB["write"](root, {"check.py": SLIP["CHECK"]})
    return LAB["create_trial"](
        root, base_files=BASE, head_files=proposal(case), task=TASK, acceptance=None,
        base_subject="Show origin names", head_subject="Show destination on each route card",
    )


def handoff(root, mode):
    """Record a production-only repair while the separate test obligation stays open."""
    if mode not in ("current", "original", "missing"):
        raise ValueError("Choose current, original or missing")
    trial = create(root, "ignored")
    project = Path(trial["project"])
    route = project / "Routes.cs"
    original = route.read_bytes()
    LAB["write"](project, {"Routes.cs": proposal("valid")["Routes.cs"]})
    rows = []
    for name in ("Program.cs", "Routes.cs"):
        if name == "Program.cs" and mode == "missing":
            continue
        data = original if name == "Routes.cs" and mode == "original" else (project / name).read_bytes()
        rows.append(dict(path=name, action="modified", mode="100644",
                         sha256=hashlib.sha256(data).hexdigest()))
    receipt = dict(base=trial["base"], head=trial["head"], changes=rows)
    (root / "manifest.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return trial


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="stops-")), mode)
                      for mode in ("ignored", "wrong", "valid")]))
