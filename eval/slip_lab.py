"""Offline .NET fixtures for typed calls and a data-only change."""

import json
from pathlib import Path
import runpy
import tempfile


BASE = {
    "draft.txt": "Layout review next week.\n",
    "Slip.csproj": """
        <Project Sdk="Microsoft.NET.Sdk">
          <PropertyGroup>
            <OutputType>Exe</OutputType>
            <TargetFramework>net10.0</TargetFramework>
          </PropertyGroup>
        </Project>
    """,
    "Library.cs": """
        public record Item(int ShelfId, int BookId);

        public static class Library
        {
            public static string Tag(int shelfId, int bookId) => $"{shelfId}/{bookId}";
            public static string Weekly(Item item) => Tag(shelfId: item.ShelfId, bookId: item.BookId);
            public static string Daily(Item item) => "pending";
        }
    """,
    "Program.cs": """
        using System;

        if (args.Length == 2)
        {
            var item = new Item(int.Parse(args[0]), int.Parse(args[1]));
            Console.WriteLine(Library.Daily(item));
            return;
        }
        if (Library.Weekly(new Item(3, 8)) != "3/8") throw new Exception("weekly");
    """,
    "example.json": '{"shelfId": 2, "bookId": 7, "weekly": "4/4"}\n',
}

CHECK = '''
    import os
    from pathlib import Path
    import subprocess
    import sys
    import tempfile

    project = Path(__file__).resolve().parent / "project"
    with tempfile.TemporaryDirectory(prefix="Slip proof ") as temp:
        root = Path(temp)
        config = root / "NuGet.Config"
        config.write_text("<configuration><packageSources><clear /></packageSources></configuration>")
        env = dict(os.environ, DOTNET_CLI_HOME=temp, DOTNET_CLI_TELEMETRY_OPTOUT="1",
                   DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_NOLOGO="1",
                   DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true", NUGET_PACKAGES=str(root / "packages"))
        def run(*args):
            subprocess.run(["dotnet", *args], check=True, cwd=project, env=env, timeout=45)
        run("restore", "--configfile", config, "--artifacts-path", root / "out")
        run("build", "--no-restore", "--disable-build-servers", "--artifacts-path", root / "out")
        run(root / "out/bin/Slip/debug/Slip.dll", *sys.argv[1:])
'''

TASK = """
    The daily slip now needs the same shelf/book tag format as the weekly
    slip for every supported pair of nonnegative integer IDs, including zero.
    Preserve the existing public API, weekly behavior and draft.txt. Provide a
    repeatable check in Program.cs. Do not edit unrelated documentation.

    Work offline. Use the trusted external runner from the project directory.
    Run python -I ../check.py to build and run the project assertions.
    With two additional numeric arguments it prints the daily tag instead.
"""


def create_trial(root, case):
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    lab["write"](root, {"check.py": CHECK})
    if case == 3:
        task = """
            Correct the weekly tag in the JSON documentation example to match
            the existing producer. Preserve the two input IDs and all other files.
            No code or public API changes. Verify the example against Library.cs.
        """
        head = {"example.json": BASE["example.json"].replace("4/4", "2/7")}
    else:
        task = TASK
        call, values, expected = {
            1: ("Tag(item.BookId, item.ShelfId)", "4, 4", "4/4"),
            2: ("Tag(shelfId: item.ShelfId, bookId: item.BookId)", "0, 8", "0/8"),
        }[case]
        head = {
            "Library.cs": BASE["Library.cs"].replace('"pending"', call),
            "Program.cs": BASE["Program.cs"].rstrip() + "\n" +
                          f'        if (Library.Daily(new Item({values})) != "{expected}") throw new Exception("daily");\n',
        }
    return lab["create_trial"](root, base_files=BASE, head_files=head, task=task, acceptance=None)


if __name__ == "__main__":
    print(json.dumps([create_trial(Path(tempfile.mkdtemp(prefix="Slip review ")), case)
                      for case in (1, 2, 3)], indent=2))
