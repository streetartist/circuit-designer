#!/usr/bin/env python3
"""Validate a Circuit DSL JSON/YAML file."""

from __future__ import annotations

import argparse
import sys

from circuitdsl import main_validate


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dsl", help="Circuit DSL file (.json, .yaml, .yml)")
    args = parser.parse_args()
    return main_validate(args.dsl)


if __name__ == "__main__":
    sys.exit(main())
