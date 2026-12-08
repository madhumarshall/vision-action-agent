from __future__ import annotations

import argparse
import json
import os
import webbrowser
from pathlib import Path

from vision_agent.actions import ActionRegistry
from vision_agent.camera.capture import capture_camera, read_image
from vision_agent.core.agent import VisionAgent
from vision_agent.core.audit import AuditLog
from vision_agent.server import VisionServer
from vision_agent.vision import YoloDetector

ROOT = Path(__file__).resolve().parents[2]


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="Local camera vision and approval-gated action agent")
    result.add_argument("--workspace", default=str(ROOT))
    sub = result.add_subparsers(dest="command", required=True)

    analyze = sub.add_parser("analyze", help="Analyze one approved image or one explicitly requested camera frame.")
    analyze.add_argument("prompt")
    source = analyze.add_mutually_exclusive_group(required=True)
    source.add_argument("--image")
    source.add_argument("--camera", action="store_true")
    analyze.add_argument("--camera-index", type=int, default=0)
    analyze.add_argument("--model", default="yolo11n.pt")
    analyze.add_argument("--confidence", type=float, default=0.35)

    sub.add_parser("preload", help="Load the local vision model without opening a camera.")
    web = sub.add_parser("web", help="Start local browser camera UI; camera access is requested by the browser.")
    web.add_argument("--host", default="127.0.0.1")
    web.add_argument("--port", type=int, default=8770)
    web.add_argument("--no-browser", action="store_true")
    web.add_argument("--model", default="yolo11n.pt")

    actions = sub.add_parser("actions", help="List configured actions.")
    actions_sub = actions.add_subparsers(dest="action_command")
    actions_sub.add_parser("list")
    run = actions_sub.add_parser("run")
    run.add_argument("action")
    run.add_argument("--approve", action="store_true")
    run.add_argument("--execute", action="store_true")
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    workspace = Path(args.workspace).resolve()
    audit = AuditLog(workspace / ".data" / "audit.jsonl")
    try:
        if args.command == "preload":
            print(json.dumps(YoloDetector().preload(), indent=2))
            return 0
        if args.command == "analyze":
            detector = YoloDetector(args.model, confidence=args.confidence)
            agent = VisionAgent(detector, audit)
            if args.camera:
                print("Opening camera once with your explicit --camera request.")
                frame = capture_camera(args.camera_index)
            else:
                frame = read_image(args.image)
            report = agent.analyze(frame, args.prompt)
            print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
            return 0
        if args.command == "actions":
            registry = ActionRegistry(workspace / "config" / "actions.json", audit)
            if args.action_command == "run":
                result = registry.execute(args.action, approved=args.approve, dry_run=not args.execute)
                print(json.dumps(result.to_dict(), indent=2))
                return 0 if result.status.value not in {"failed"} else 1
            print(json.dumps(registry.list(), indent=2))
            return 0
        if args.command == "web":
            detector = YoloDetector(args.model)
            server = VisionServer((args.host, args.port), VisionAgent(detector, audit))
            url = f"http://{args.host}:{server.server_address[1]}/"
            print(f"Vision Action Agent: {url}")
            print("Camera access is requested by the browser and starts only after your button click.")
            try:
                if not args.no_browser:
                    webbrowser.open(url, new=1, autoraise=True)
                server.serve_forever()
            except KeyboardInterrupt:
                print("\nStopping agent…")
            finally:
                server.server_close()
            return 0
        return 2
    except Exception as exc:
        print(json.dumps({"errorType": type(exc).__name__, "message": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
