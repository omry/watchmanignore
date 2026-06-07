# watchmanignore

Generate a conservative `.watchmanconfig` from `.gitignore` files.

Watchman does not read `.gitignore` directly. This tool extracts only simple
directory ignore entries and writes them as Watchman's `ignore_dirs`.

It intentionally skips complex `.gitignore` patterns such as globs, negations,
and character classes. The generated config is a performance hint, not a full
translation of Git ignore semantics.

## Usage

Install editable from the repo:

```bash
python3 -m pip install -e ~/dev/watchmanignore
```

Preview:

```bash
watchmanignore /path/to/repo
```

Write `/path/to/repo/.watchmanconfig`:

```bash
watchmanignore /path/to/repo --write
```

Check whether the checked-in config is current:

```bash
watchmanignore /path/to/repo --check
```

You can also run the script directly without installing:

```bash
python3 ~/dev/watchmanignore/watchmanignore.py /path/to/repo
```

By default, the tool reads only the root `.gitignore`. That keeps generation
fast even before Watchman is configured. Use `--discover-nested` to scan for
nested `.gitignore` files. Discovery prunes common heavy directories such as
`.nox`, `.git`, `.sl`, and `node_modules`. Add more prune names with
`--prune-dir NAME`.

## Why Conservative?

Watchman ignores are stronger than Git ignores: ignored paths become invisible
to Watchman's change queries. That is useful for large generated trees, but it
should only be used for directories that should never be source-controlled.

## Development

Run tests:

```bash
python3 -m pytest
```
