import argparse
import json
import sys

from Core.models import MediaType
from Core.pipeline import verify


def main():
    parser = argparse.ArgumentParser(description="EvidenceLens claim verification")
    parser.add_argument("raw_input", help="Raw text or local media path")
    parser.add_argument("--caption", default="", help="Claim/caption attached to the content")
    parser.add_argument("--type", choices=[m.value for m in MediaType], default=None)
    parser.add_argument("--no-llm", action="store_true", help="Use deterministic local fallbacks")

    args = parser.parse_args()
    media_type = MediaType(args.type) if args.type else None

    try:
        report = verify(
            args.raw_input,
            claimed_caption=args.caption,
            media_type=media_type,
            use_llm=not args.no_llm,
        )
        print(json.dumps(report.as_dict(), indent=2))
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
