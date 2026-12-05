"""Render a release into a separate directory, preserving the Git source."""
import argparse
from html import escape
from pathlib import Path
import shutil

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("version")
parser.add_argument("output", type=Path)
args = parser.parse_args()
source = Path(__file__).resolve().parents[1] / "site"
shutil.copytree(source, args.output, dirs_exist_ok=True)
page = args.output / "index.html"
html = page.read_text(encoding="utf-8")
if html.count("__VERSION__") != 1:
    raise SystemExit("Expected one version placeholder")
page.write_text(html.replace("__VERSION__", escape(args.version)), encoding="utf-8")
