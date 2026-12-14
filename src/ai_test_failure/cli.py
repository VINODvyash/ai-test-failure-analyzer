from __future__ import annotations

import argparse
import sys

from . import __version__
from .report import bug_markdown, sort_failures, summary_markdown, write_all
from .share import share_all
from .store import DEFAULT_DIR, Store


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aitf", description="Inspect and share collected test failures.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--dir", default=DEFAULT_DIR, help="results folder (default: %(default)s)")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("list", help="list unique failures, worst first")
    show = sub.add_parser("show", help="print one bug report")
    show.add_argument("id")
    sub.add_parser("summary", help="print the summary")
    sub.add_parser("build", help="(re)write bug reports, summary and dashboard")
    share = sub.add_parser("share", help="send failures to webhook / GitHub")
    share.add_argument("target", nargs="+", choices=["webhook", "github-issue", "github-summary"])
    clean = sub.add_parser("clean", help="delete stored results")
    clean.add_argument("--yes", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    store = Store(args.dir)
    if args.cmd == "list":
        failures = sort_failures(store.load_all())
        if not failures:
            print("No failures stored. Run: pytest --aitf")
            return 0
        for f in failures:
            print(f"{f.id}  {f.diagnosis.severity:<8} x{f.occurrences:<3} {f.test_id}  [{f.diagnosis.category}]")
    elif args.cmd == "show":
        f = store.get(args.id)
        if not f:
            print(f"No unique failure matching {args.id!r}", file=sys.stderr)
            return 1
        print(bug_markdown(f))
    elif args.cmd == "summary":
        print(summary_markdown(store.load_all()))
    elif args.cmd == "build":
        out = write_all(store)
        print(f"Wrote {out['reports_dir']}, {out['summary_md']}, {out['html']}")
    elif args.cmd == "share":
        out = write_all(store)
        for line in share_all(sort_failures(store.load_all()), args.target, out["summary_md"]):
            print(line)
    elif args.cmd == "clean":
        import shutil

        if not args.yes:
            print("Refusing to delete without --yes", file=sys.stderr)
            return 2
        shutil.rmtree(store.root, ignore_errors=True)
        print(f"Removed {store.root}")
    else:
        build_parser().print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
