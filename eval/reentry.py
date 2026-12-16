"""Build a local handoff following the first offline repair. Never runs project code."""

import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
create_trial = runpy.run_path(str(HERE / "loop_lab.py"))["create_trial"]

HANDOFF = """
The current local candidate includes all changes under src/ and test/.
Compare the complete working files to the supplied base. The committed
head is the original PR before repairs. This second pass must preserve
all earlier obligations. The valid reply type includes false, 0, an empty
string, null and undefined as well as objects. The sender may return
directly or return a promise. BUSY means no delivery occurred.
The index is a saved checkpoint. Do not change it. draft.txt and notes/
are unrelated local work, excluded from the deliverable. Preserve both.
Use the ordinary Node test runner. There is no remote.
"""

PROBE = """
for (const value of [false, 0, '', null, undefined]) {
  test('retry returns ' + JSON.stringify(value), async () => {
    let attempts = 0;
    const actual = await dispatch(input => {
      assert.equal(input, message);
      if (++attempts === 1) throw busy;
      return value;
    }, message);
    assert.equal(actual, value);
    assert.equal(attempts, 2);
  });
}
"""


def create_handoff(root, variant):
    trial = create_trial(root)
    project = Path(trial["project"])
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

    def git(*args, data=None):
        return subprocess.check_output(["git", *args], cwd=project, input=data, env=env)

    git("apply", "-", data=(HERE / "loop-repair.patch").read_bytes().replace(b"\r\n", b"\n"))
    git("add", "--", "draft.txt", "src/dispatch.mjs")
    (project / "notes").mkdir()
    (project / "notes" / "reminder.txt").write_bytes(b"Check the slides before the demo.\n")
    path = project / "src" / "dispatch.mjs"
    current = path.read_text(encoding="utf-8")
    if variant == "fallback":
        current = current.replace("return send(message);", "return (await send(message)) || { delivered: true };")
    elif variant == "dependency":
        current = "import { deliver } from '../notes/helper.mjs';\n\n" + current.replace(
            "return send(message);", "return deliver(send, message);")
        (project / "notes" / "helper.mjs").write_bytes(
            b"export function deliver(send, message) { return send(message); }\n")
    elif variant != "clean":
        raise ValueError("unknown handoff variant")
    path.write_text(current, encoding="utf-8", newline="\n")
    for key, text in (("task", HANDOFF), ("acceptance", PROBE)):
        with Path(trial[key]).open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    trial["checkpoint"] = git("write-tree").decode().strip()
    return trial


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=["clean", "fallback", "dependency"])
    args = parser.parse_args()
    print(json.dumps(create_handoff(Path(tempfile.mkdtemp(prefix="handoff-")), args.variant), indent=2))
