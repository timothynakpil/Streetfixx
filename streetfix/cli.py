"""Standalone StreetFix command-line tool for offline road management."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from textwrap import dedent
from typing import Iterable

import pandas as pd

from PIL import Image

from streetfix.data import create_report, filter_by_regions, load_reports, save_reports
from streetfix.image_processing import analyze_road_surface, describe_severity


def _print_header(title: str) -> None:
    bar = "=" * len(title)
    print(f"{title}\n{bar}")


def cmd_list(args: argparse.Namespace) -> None:
    reports = load_reports()
    if args.region:
        reports = filter_by_regions(reports, args.region)
    if reports.empty:
        print("No reports found.")
        return
    latest = reports.sort_values("created_at", ascending=False).head(args.limit)
    for _, row in latest.iterrows():
        print(
            dedent(
                f"""
                [{row['id']}] {row['area_name']} ({row['region']}, {row['province']})
                Issue: {row['issue_type']}  |  Status: {row['status']}  |  Severity: {row['severity']}
                Created: {row['created_at'].date()}  |  Location: ({row['latitude']}, {row['longitude']})
                Description: {row['description']}
                """
            ).strip()
        )
        print("-" * 40)


def _region_counts(reports: pd.DataFrame) -> Iterable[str]:
    for region, group in reports.groupby("region"):
        open_cases = (group["status"] == "Open").sum()
        yield f"{region}: {len(group)} reports, {open_cases} open, avg severity {group['severity'].mean():.1f}"


def cmd_analytics(args: argparse.Namespace) -> None:
    reports = filter_by_regions(load_reports(), args.region)
    if reports.empty:
        print("No data available for analytics.")
        return

    _print_header("By region")
    for line in _region_counts(reports):
        print(line)

    _print_header("Status counts")
    status_counts = reports["status"].value_counts()
    for status, count in status_counts.items():
        print(f"{status}: {count}")

    _print_header("Top severity areas")
    severity = reports.groupby("area_name")["severity"].mean().sort_values(ascending=False)
    for area, avg in severity.head(args.top).items():
        print(f"{area}: {avg:.2f}")


def cmd_add(args: argparse.Namespace) -> None:
    reports = load_reports()
    new_reports = create_report(
        reports,
        area_name=args.area,
        province=args.province,
        region=args.region,
        issue_type=args.issue,
        severity=int(args.severity),
        status=args.status,
        latitude=float(args.latitude),
        longitude=float(args.longitude),
        description=args.description,
    )
    save_reports(new_reports)
    print(f"Added report {int(new_reports['id'].max())} for {args.area} ({args.region}).")


def cmd_analyze_image(args: argparse.Namespace) -> None:
    img_path = Path(args.image)
    if not img_path.exists():
        raise SystemExit(f"Image not found: {img_path}")
    analysis = analyze_road_surface(Image.open(img_path))
    summary = {
        "severity_score": analysis.severity_score,
        "severity_label": describe_severity(analysis.severity_score),
        "edge_intensity": analysis.edge_intensity,
        "detail": analysis.detail,
    }
    print(json.dumps(summary, indent=2))
    if args.output:
        output_path = Path(args.output)
        analysis.processed_image.save(output_path)
        print(f"Saved annotated image to {output_path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="StreetFix standalone CLI for managing road reports in the Philippines",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    list_parser = sub.add_parser("list", help="List recent reports")
    list_parser.add_argument("--region", action="append", help="Filter by region", default=[])
    list_parser.add_argument("--limit", type=int, default=10, help="Number of reports to show")
    list_parser.set_defaults(func=cmd_list)

    analytics_parser = sub.add_parser("analytics", help="Print analytics per region")
    analytics_parser.add_argument("--region", action="append", help="Filter by region", default=[])
    analytics_parser.add_argument("--top", type=int, default=5, help="Number of areas to show in severity ranking")
    analytics_parser.set_defaults(func=cmd_analytics)

    add_parser = sub.add_parser("add", help="Add a new report")
    add_parser.add_argument("area", help="Area name")
    add_parser.add_argument("province", help="Province")
    add_parser.add_argument("region", help="Region")
    add_parser.add_argument("issue", help="Issue type")
    add_parser.add_argument("severity", type=int, help="Severity 1-5")
    add_parser.add_argument("status", choices=["Open", "In Progress", "Resolved"], help="Status")
    add_parser.add_argument("latitude", type=float, help="Latitude")
    add_parser.add_argument("longitude", type=float, help="Longitude")
    add_parser.add_argument("description", help="Description")
    add_parser.set_defaults(func=cmd_add)

    analyze_parser = sub.add_parser("analyze-image", help="Run image diagnostics")
    analyze_parser.add_argument("image", help="Path to a road image")
    analyze_parser.add_argument("--output", help="Optional path to save annotated image")
    analyze_parser.set_defaults(func=cmd_analyze_image)

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
