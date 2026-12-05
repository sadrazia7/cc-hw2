"""Audit the two exercise images saved with docker save."""
import argparse
import tarfile
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive")
parser.add_argument("--expect", choices=("present", "absent"), required=True)
args = parser.parse_args()
value = Path(__file__).with_name("secret.txt").read_bytes().strip()
hits = []
with tarfile.open(args.archive) as archive:
    manifest = json.load(archive.extractfile("manifest.json"))
    for image in manifest:
        if value in archive.extractfile(image["Config"]).read():
            hits.append("image configuration")
        for index, layer in enumerate(image["Layers"], start=1):
            with tarfile.open(fileobj=archive.extractfile(layer), mode="r|*") as data:
                for entry in data:
                    if entry.name.endswith("/.wh.secret.txt"):
                        print(f"Layer {index}: {entry.name}")
                    if entry.isfile() and value in data.extractfile(entry).read():
                        hits.append(f"Layer {index}: {entry.name}")
                        if args.expect == "present":
                            print(f"Layer {index}: exercise value = {value.decode()}")
print("Matches:", hits)
raise SystemExit(bool(hits) != (args.expect == "present"))
