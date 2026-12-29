# layered-ini-merge

Merge layered INI configuration files for log archive jobs. Files are read from left to right, so keys in later files replace earlier keys while unrelated sections are preserved.

## Quick start

```sh
python inimerge.py base.ini local.ini --out merged.ini
```

The command prints a one-line summary unless `--quiet` is used.

## Flags

| Flag | Required | Default | Description |
| --- | --- | --- | --- |
| `inputs` | yes | none | One or more INI files, ordered base first |
| `--out` | yes | none | Destination for the merged INI |
| `--quiet` | no | off | Skip the success summary |

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Merge completed and output was written |
| `2` | An input file could not be read or parsed |

Duplicate sections or keys inside one file are parse errors and also return `2`.

## Input example

`base.ini`

```ini
[archive]
root = /srv/logs
retention_days = 30
compress = true
```

`local.ini`

```ini
[archive]
retention_days = 14
[upload]
bucket = cold-store
```

Run:

```sh
python inimerge.py base.ini local.ini --out merged.ini
```

`merged.ini`

```ini
[archive]
root = /srv/logs
retention_days = 14
compress = true

[upload]
bucket = cold-store
```

## Development

```sh
python -m unittest discover -s tests -v
python -m py_compile inimerge.py
```

Options keep their original case. Values are written as plain strings, so quoting and inline comments are not preserved.
