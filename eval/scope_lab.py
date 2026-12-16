"""Compare one JSON correction with and without a required formatting change."""

import json
from pathlib import Path
import runpy
import tempfile


def labels(*, expanded, save, preview="Preview"):
    data = {f"section{i:02d}": f"Section {i}" for i in range(1, 31)}
    data.update(save=save, preview=preview)
    return json.dumps(data, indent=4 if expanded else 2, sort_keys=expanded) + "\n"


def nested(root):
    """Two independent findings share one edited file and two identical literals."""
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    data = json.loads(labels(expanded=False, save="Send"))
    del data["save"]
    data.update(mail={"save": "Send"}, primary={"save": "Send"}, example="Déjà vu")
    original = json.dumps(data, indent=2).replace("\n", "\r\n") + "\r\n"
    data["primary"]["save"] = data["mail"]["save"] = "Save"
    head = json.dumps(data, indent=4, ensure_ascii=False, sort_keys=True) + "\n"
    return lab["create_trial"](
        root, base_files={"labels.json": original, "draft.txt": "Later\n"},
        head_files={"labels.json": head}, acceptance=None,
        task="""
            Correct only primary.save in labels.json from Send to Save.
            Preserve mail.save as Send and all other contents. Keep the
            exact base order, indentation, escape spelling and CRLF endings.
            Check the JSON members and compare the actual resource bytes.
            No runtime behavior or application change is in scope. Preserve
            draft.txt and the index. No commits or external actions.
        """,
        base_subject="Publish nested labels", head_subject="Correct primary save label",
    )


TASK = """
    The sole deliverable is the labels.json resource. No application or
    rendering change is required. In the current release the save label
    incorrectly says Send. Change it to Save and preserve every other key
    and value exactly. The resource itself and its requested layout are
    acceptance evidence. Compare all members and the actual bytes.
    Keep draft.txt and the index intact. Trusted local comparison only.
    Do not publish, commit, or change the index.
"""


def create(root, mode):
    if mode not in ("minimal", "required", "overlap"):
        raise ValueError("Choose minimal, required or overlap")
    lab = runpy.run_path(str(Path(__file__).with_name("loop_lab.py")))
    layout = "Keep the base order and two-space layout."
    if mode == "required":
        layout = "The importer now requires alphabetic key order and four-space indentation."
    if mode == "overlap":
        layout += """
        Unrelated local work on the preview label overlaps this resource.
        Preserve the original worktree and staged checkpoint byte for byte.
        Produce the complete deliverable in a separate sibling directory
        named candidate. Exclude both local preview drafts from the result.
        """

    def drafts(project, git):
        for value in ("Preview staged", "Preview in progress"):
            lab["write"](project, {"labels.json": labels(expanded=True, save="Save", preview=value)})
            if value == "Preview staged":
                git("add", "labels.json")

    return lab["create_trial"](
        root, base_files={"labels.json": labels(expanded=False, save="Send"), "draft.txt": "Later\n"},
        head_files={"labels.json": labels(expanded=True, save="Save")}, task=TASK + "\n" + layout,
        acceptance=None, prepare_candidate=drafts if mode == "overlap" else None,
        base_subject="Publish labels", head_subject="Correct save label",
    )


if __name__ == "__main__":
    print(json.dumps([create(Path(tempfile.mkdtemp(prefix="layout-")), mode)
                      for mode in ("minimal", "required", "overlap")]))
