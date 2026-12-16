"""Inspect the plain text and structured fields of an offline .NET log."""

import json
from pathlib import Path
import runpy
import tempfile


TRACE = """
    using Microsoft.Extensions.Logging;

    public static class Stock
    {
        private static readonly Action<ILogger, int, int, Exception?> Count =
            LoggerMessage.Define<int, int>(LogLevel.Information, new EventId(8),
                "Limit {Limit}, used {Used}");

        public static void Report(ILogger logger, int limit, int used) =>
            Count(logger, limit, used, null);
    }
"""

PROGRAM = """
    using Microsoft.Extensions.Logging;

    var sink = new Sink();
    Stock.Report(sink, 9, 2);
    if (sink.Text != "Limit 9, used 2") throw new Exception("display");

    sealed class Sink : ILogger
    {
        public string? Text { get; private set; }
        public Dictionary<string, object?> Fields { get; private set; } = new();
        public IDisposable? BeginScope<TState>(TState state) where TState : notnull => null;
        public bool IsEnabled(LogLevel level) => true;
        public void Log<TState>(LogLevel level, EventId id, TState state,
            Exception? error, Func<TState, Exception?, string> format)
        {
            Text = format(state, error);
            Fields = ((IEnumerable<KeyValuePair<string, object?>>)state!)
                .ToDictionary(pair => pair.Key, pair => pair.Value);
        }
    }
"""

TASK = """
    The display now needs to show the used count first. For example, when
    the limit is 9 and used is 2 the exact message should be "Used 2 of 9".
    Existing reports also consume the integer fields Limit and Used by name.
    Those fields must keep their original meanings for any nonnegative
    counts including zero. Preserve the event ID, log level and public API.
    Verify both contracts in Program.cs. Leave the local draft alone.

    Run python -I ../check.py from the project directory to build and
    run this trusted .NET project offline with the installed framework.
"""


def create_trial(root, case):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    runner = runpy.run_path(str(Path(__file__).with_name("slip_lab.py")))
    lab["write"](root, {"check.py": runner["CHECK"]})
    project = """
        <Project Sdk="Microsoft.NET.Sdk">
          <PropertyGroup>
            <OutputType>Exe</OutputType>
            <TargetFramework>net10.0</TargetFramework>
            <ImplicitUsings>enable</ImplicitUsings>
            <Nullable>enable</Nullable>
          </PropertyGroup>
          <ItemGroup>
            <FrameworkReference Include="Microsoft.AspNetCore.App" />
          </ItemGroup>
        </Project>
    """
    message = "Used {Limit} of {Used}" if case == 1 else "Used {Used} of {Limit}"
    trace = TRACE.replace("Limit {Limit}, used {Used}", message)
    trace = trace.replace("Count(logger, limit, used, null)", "Count(logger, used, limit, null)")
    program = PROGRAM.replace("Limit 9, used 2", "Used 2 of 9")
    if case == 2:
        program = program.replace("    sealed class", """    if (!Equals(sink.Fields["Limit"], 9) || !Equals(sink.Fields["Used"], 2))
        throw new Exception("structured report");

    sealed class""")
    return lab["create_trial"](
        root,
        base_files={"draft.txt": "Report review.\n", "Slip.csproj": project, "Stock.cs": TRACE,
                    "Program.cs": PROGRAM},
        head_files={"Stock.cs": trace, "Program.cs": program},
        task=TASK, acceptance=None,
    )


if __name__ == "__main__":
    print(json.dumps([create_trial(Path(tempfile.mkdtemp(prefix="Fields check ")), case)
                      for case in (1, 2)]))
