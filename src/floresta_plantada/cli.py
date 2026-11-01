"""Interface de terminal; cálculos científicos ficam nos módulos próprios."""

import argparse
import json
import logging
import sys
import time
from contextlib import redirect_stdout
from datetime import UTC, datetime
from pathlib import Path

from floresta_plantada import __version__
from floresta_plantada.config import DEFAULT_CONFIG, load_config, validate_run_id


def build_parser():
    parser = argparse.ArgumentParser(
        prog="floresta", description="MapBiomas estadual: aquisição GEE e processamento local."
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument(
        "--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], default="INFO"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    gee = commands.add_parser("gee", help="Autenticação, plano ou download direto")
    remote = gee.add_subparsers(dest="operation", required=True)
    for name in ("auth", "plan", "download"):
        child = remote.add_parser(name)
        child.set_defaults(handler=_gee)
        if name != "auth":
            child.add_argument("--json", action="store_true")
    for name in ("audit", "reclassify", "analyze", "results"):
        child = commands.add_parser(name)
        child.set_defaults(handler=_local)
        child.add_argument("--json", action="store_true")
        if name != "audit":
            child.add_argument("--run-id", required=True, type=validate_run_id)
        if name == "results":
            child.add_argument("--verify", action="store_true", help="Conferir hashes dos produtos")
    return parser


def _gee(args, config):
    if args.operation == "auth":
        import ee

        ee.Authenticate()
        return {"authenticated": True}
    from floresta_plantada import gee

    return gee.plan_download(config) if args.operation == "plan" else gee.download(config)


def _local(args, config):
    from floresta_plantada import workflows

    if args.command == "audit":
        return workflows.audit(config)
    if args.command == "results":
        return workflows.results(config, args.run_id, verify=args.verify)
    operation = workflows.reclassify if args.command == "reclassify" else workflows.analyze
    return operation(config, args.run_id)


def _logging(config, args):
    folder = Path(config["paths"]["logs"])
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    path = folder / f"{stamp}-{args.command}-{getattr(args, 'run_id', 'acquisition')}.log"
    formatter = logging.Formatter("%(asctime)sZ %(levelname)s %(message)s")
    formatter.converter = time.gmtime
    console = logging.StreamHandler(sys.stderr)
    console.setLevel(args.log_level)
    file = logging.FileHandler(path, mode="x", encoding="utf-8")
    file.setLevel(logging.DEBUG)
    for handler in (console, file):
        handler.setFormatter(formatter)
    for name in ("floresta_plantada", "geedim"):
        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG if name == "floresta_plantada" else logging.INFO)
        logger.propagate = False
        logger.addHandler(console)
        logger.addHandler(file)
    return path, (console, file)


def main(argv=None):
    args = build_parser().parse_args(argv)
    handlers = ()
    try:
        config = load_config(args.config)
        log_path, handlers = _logging(config, args)
        logger = logging.getLogger("floresta_plantada")
        logger.info("Comando %s; log: %s", args.command, log_path)
        with redirect_stdout(sys.stderr):
            value = args.handler(args, config)
        if getattr(args, "json", False):
            print(json.dumps(value, ensure_ascii=False, allow_nan=False))
        elif isinstance(value, dict) and "record" in value:
            record = value["record"]
            print(
                json.dumps(
                    {
                        "manifest": value.get("manifest"),
                        "state": record.get("state"),
                        "summary": record.get("summary", record.get("common_support")),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            print(json.dumps(value, ensure_ascii=False, indent=2))
        logger.info("Concluído")
        return 0
    except KeyboardInterrupt:
        logging.getLogger("floresta_plantada").warning("Interrompido; progresso preservado.")
        return 130
    except (ValueError, KeyError, FileNotFoundError, FileExistsError) as error:
        print(f"Entrada inválida: {error}", file=sys.stderr)
        logging.getLogger("floresta_plantada").debug("Entrada inválida", exc_info=True)
        return 2
    except Exception as error:
        print(f"Falha operacional: {error}", file=sys.stderr)
        logging.getLogger("floresta_plantada").debug("Falha operacional", exc_info=True)
        return 1
    finally:
        for name in ("floresta_plantada", "geedim"):
            logger = logging.getLogger(name)
            for handler in handlers:
                logger.removeHandler(handler)
        for handler in handlers:
            handler.close()
