"""Package the built site from an exact, clean Git source revision."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from deploy.archive import package_site


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def main():
    if sys.version_info[:3] != (3, 14, 6) or zlib.ZLIB_RUNTIME_VERSION != "1.2.12":
        raise ValueError("Python 3.14.6 with zlib 1.2.12 is required")
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    revision = git("rev-parse", "HEAD")
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("source checkout is dirty")
    source = json.loads(Path("dist/source.json").read_text())
    if source.get("validated") is not True:
        raise ValueError("built source was not validated")
    if source.get("sourceRevision") != revision:
        raise ValueError("built source revision mismatch")
    output = args.output or Path(f"orbit-loom-{revision}.tar.gz")
    digest = package_site("dist", output)
    print(f"{output.name} sha256:{digest}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"package failed: {error}", file=sys.stderr)
        sys.exit(1)
