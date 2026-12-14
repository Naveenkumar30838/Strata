import argparse
import sys
import webbrowser

from stratadb import MigrationOptions, migrate, test_connection


def _cmd_test(args: argparse.Namespace) -> int:
    summary = test_connection(args.uri, engine=args.engine)
    print(summary)
    return 0


def _cmd_migrate(args: argparse.Namespace) -> int:
    options = MigrationOptions(
        drop_existing=not args.keep_existing,
        copy_views=not args.no_views,
        copy_triggers=not args.no_triggers,
        batch_size=args.batch_size,
    )
    migrate(
        source=args.source,
        destination=args.destination,
        options=options,
        engine=args.engine,
        on_log=print,
    )
    return 0


def _cmd_web(args: argparse.Namespace) -> int:
    try:
        import uvicorn
        from stratadb.server import app
    except ImportError:
        print('Web UI dependencies missing. Install with: pip install "strataofficial[ui]"')
        return 1

    url = f"http://{args.host}:{args.port}"
    print(f"Strata Studio running at {url}")
    if not args.no_browser:
        webbrowser.open(url)
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


def _cmd_desktop(_args: argparse.Namespace) -> int:
    try:
        from stratadb.desktop import main as launch_desktop
    except ImportError:
        print('Desktop dependencies missing. Install with: pip install "strataofficial[desktop]"')
        return 1

    launch_desktop()
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="strata",
        description="Strata — Local & cloud database migration CLI and desktop studio",
    )
    sub = parser.add_subparsers(dest="command")

    p_test = sub.add_parser("test", help="Test a database connection URI")
    p_test.add_argument("--uri", required=True, help="Database connection URI")
    p_test.add_argument("--engine", default="MySQL", help="Database engine (default: MySQL)")
    p_test.set_defaults(func=_cmd_test)

    p_mig = sub.add_parser("migrate", help="Move a full database from source to destination")
    p_mig.add_argument("--from", dest="source", required=True, help="Source URI")
    p_mig.add_argument("--to", dest="destination", required=True, help="Destination URI")
    p_mig.add_argument("--engine", default="MySQL", help="Database engine (default: MySQL)")
    p_mig.add_argument("--keep-existing", action="store_true", help="Do not drop existing destination tables")
    p_mig.add_argument("--no-views", action="store_true", help="Skip migrating views")
    p_mig.add_argument("--no-triggers", action="store_true", help="Skip migrating triggers")
    p_mig.add_argument("--batch-size", type=int, default=1000, help="Rows per insert batch")
    p_mig.set_defaults(func=_cmd_migrate)

    p_web = sub.add_parser("web", help="Launch Strata web UI in your browser")
    p_web.add_argument("--host", default="127.0.0.1")
    p_web.add_argument("--port", type=int, default=8000)
    p_web.add_argument("--no-browser", action="store_true")
    p_web.set_defaults(func=_cmd_web)

    p_desk = sub.add_parser("desktop", help="Launch Strata native desktop window")
    p_desk.set_defaults(func=_cmd_desktop)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(0)

    try:
        code = args.func(args)
        sys.exit(code)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()