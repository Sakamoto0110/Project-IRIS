"""Copy tracked tool sources to a working directory without replacing local files."""
import filecmp
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def files():
    result = subprocess.run(["git", "ls-files", "-z", "--", "Tools/"], cwd=REPO,
                            check=True, stdout=subprocess.PIPE)
    paths = [Path(s.decode("utf-8")).relative_to("Tools") for s in result.stdout.split(b"\0") if s]
    if not paths:
        raise ValueError("Run staging from a Git checkout with tracked tools.")
    for path in paths:
        yield path


def stage(destination, dry_run=False):
    """Prepare all paths before copying. A changed destination always wins."""
    root = destination.expanduser().resolve()
    if root.is_relative_to(REPO) and not root.is_relative_to(REPO / ".local"):
        raise ValueError("Use .local or a directory outside this checkout.")
    if root.exists() and not root.is_dir():
        raise ValueError(f"Expected a directory at {root}")
    source = REPO / "Tools"
    conflicts, pending = [], []
    unchanged = 0
    for rel in files():
        src, dest = source / rel, root / rel
        if src.resolve() != src or not src.is_file():
            raise ValueError(f"Missing or linked source {src}")
        if dest.resolve() != dest:
            raise ValueError(f"Linked destination {dest}")
        if dest.exists():
            if dest.is_file() and filecmp.cmp(src, dest, shallow=False):
                unchanged += 1
            else:
                conflicts.append(rel)
        else:
            for parent in dest.parents:
                if parent.exists():
                    if not parent.is_dir():
                        raise ValueError(f"Expected directory {parent}")
                    break
            pending.append((src, dest))
    if conflicts:
        sample = ", ".join(str(p) for p in conflicts[:5])
        raise ValueError(f"{len(conflicts)} conflicts including {sample}. Use a fresh directory.")
    if not dry_run:
        for src, dest in pending:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as output:
                output.write(src.read_bytes())
    print(f"{root} | {len(pending)} {'to copy' if dry_run else 'copied'}, {unchanged} unchanged")
