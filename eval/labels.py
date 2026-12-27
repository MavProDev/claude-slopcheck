"""Save the judges' answers where scoring looks for them.  python3 -I eval/labels.py --root R --transcripts DIR

A judge has no way to write files, so its answer is read from its log: the JSON block of its hand-back.
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from run import read_transcript  # noqa: E402


def save(root, transcripts):
    root, saved = pathlib.Path(root).resolve(), []
    for path in sorted(pathlib.Path(transcripts).rglob("agent-*.jsonl")):
        log = read_transcript(path)
        folder = re.match("Folder: " + re.escape(str(root)) + r"/((?:judging|claims|proofs)/\w+)\s", log["prompt"] or "")
        block = re.search(r"```json\s*(.*?)```", log["reply"] or "", re.S)
        if folder and block:
            target = root / folder.group(1) / "labels.json"
            if target.exists() and json.loads(target.read_text()) != json.loads(block.group(1)):
                raise SystemExit(f"{target}: two judges answered differently")
            target.write_text(json.dumps(json.loads(block.group(1)), indent=1))
            saved.append(folder.group(1))
    return saved


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--transcripts", required=True)
    a = parser.parse_args()
    print("\n".join(save(a.root, a.transcripts)) or "no answers found")
