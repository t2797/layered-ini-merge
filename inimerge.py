'''Merge layered INI configuration files.'''

from __future__ import annotations

import argparse
import configparser
import sys
from dataclasses import dataclass, field
from io import StringIO
from pathlib import Path
from typing import Iterable, Mapping


class MergeError(Exception):
    '''Raised when an input file cannot be read or parsed.'''


@dataclass(frozen=True)
class Layer:
    '''One INI file and the values it contributes.'''

    path: Path
    sections: dict[str, dict[str, str]] = field(default_factory=dict)

    @property
    def option_count(self) -> int:
        return sum(len(options) for options in self.sections.values())


@dataclass(frozen=True)
class MergeReport:
    '''Summary returned after a successful merge.'''

    output: Path
    layers: tuple[Layer, ...]
    section_count: int
    option_count: int


def read_layer(path: Path) -> Layer:
    '''Read one INI file while preserving option case.'''
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    try:
        with path.open('r', encoding='utf-8') as handle:
            parser.read_file(handle)
    except (OSError, configparser.Error) as exc:
        raise MergeError(f'cannot read {path}: {exc}') from exc
    sections = {
        section: {key: parser.get(section, key) for key in parser[section]}
        for section in parser.sections()
    }
    return Layer(path=path, sections=sections)


def merge_layers(layers: Iterable[Layer]) -> dict[str, dict[str, str]]:
    '''Merge layers left to right, replacing duplicate keys.'''
    merged: dict[str, dict[str, str]] = {}
    for layer in layers:
        for section, options in layer.sections.items():
            merged.setdefault(section, {}).update(options)
    return merged


def render_ini(sections: Mapping[str, Mapping[str, str]]) -> str:
    '''Render merged sections as INI text.'''
    if not sections:
        return ''
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    for section, options in sections.items():
        parser[section] = dict(options)
    buffer = StringIO()
    parser.write(buffer)
    return buffer.getvalue()


def write_output(path: Path, sections: Mapping[str, Mapping[str, str]]) -> None:
    '''Write merged sections to path, creating parent directories.'''
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_ini(sections), encoding='utf-8')


def build_parser() -> argparse.ArgumentParser:
    '''Build the command line parser.'''
    parser = argparse.ArgumentParser(
        prog='inimerge',
        description='Merge layered INI files from base to local override.',
    )
    parser.add_argument(
        'inputs',
        nargs='+',
        type=Path,
        metavar='INI',
        help='INI files in merge order; later files win',
    )
    parser.add_argument(
        '--out',
        required=True,
        type=Path,
        help='destination path for the merged INI',
    )
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='suppress the success summary',
    )
    return parser


def merge_files(inputs: list[Path], output: Path) -> MergeReport:
    '''Read inputs, merge them, and write the result.'''
    layers = tuple(read_layer(path) for path in inputs)
    merged = merge_layers(layers)
    write_output(output, merged)
    return MergeReport(
        output=output,
        layers=layers,
        section_count=len(merged),
        option_count=sum(len(options) for options in merged.values()),
    )


def main(argv: list[str] | None = None) -> int:
    '''Run the CLI and return a process exit code.'''
    args = build_parser().parse_args(argv)
    try:
        report = merge_files(args.inputs, args.out)
    except MergeError as exc:
        print(f'inimerge: {exc}', file=sys.stderr)
        return 2
    if not args.quiet:
        print(
            f'wrote {report.output} '
            f'({report.section_count} sections, {report.option_count} options)'
        )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
