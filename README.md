# MarkBridge

AST-based conversion between GitHub Flavoured Markdown and CommonMark, with explicit diagnostics for unsupported GFM constructs.

MarkBridge uses Pandoc to parse Markdown into a JSON Abstract Syntax Tree (AST), applies small AST-level adaptation rules, and serialises the result with the selected Markdown writer.

## Iteration 2 features

The current version provides:

- A minimal command-line interface with positional input and output paths.
- GFM to CommonMark conversion as the default direction.
- Explicit strikethrough handling:
  - `fallback`: keep the text as plain content and record a loss event.
  - `strict`: reject the conversion and return exit code `3`.
- Explicit task-list handling:
  - `fallback`: keep the visible `☒` / `☐` marker and record the loss of interactive task semantics.
  - `strict`: reject the conversion and return exit code `3`.
- Human-readable reports by default and machine-readable JSON with `--json`.
- Automated tests for normal conversion, fallback behaviour, strict rejection, code-block protection, CLI exit codes, JSON output, output re-parsing and task-marker round-tripping.

Pipe tables, autolinks, a rule framework and a web interface are not part of this iteration.

## Requirements

- Python 3.10 or newer.
- Pandoc is provided by `pypandoc-binary`; no separate Pandoc installation is required.

## Installation

From the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e .
```

After installation, the `markbridge` command is available in the virtual environment.

## Usage

Default conversion is GFM to CommonMark:

```powershell
.\.venv\Scripts\markbridge.exe input.md output.md
```

Equivalent module invocation:

```powershell
.\.venv\Scripts\python.exe -m markbridge.cli input.md output.md
```

Specify profiles and policy explicitly:

```powershell
.\.venv\Scripts\markbridge.exe input.md output.md --from gfm --to commonmark --policy fallback
```

Use strict policy:

```powershell
.\.venv\Scripts\markbridge.exe input.md output.md --policy strict
```

Print the report as JSON:

```powershell
.\.venv\Scripts\markbridge.exe input.md output.md --json
```

Convert in the reverse direction:

```powershell
.\.venv\Scripts\markbridge.exe input.md output-gfm.md --from commonmark --to gfm
```

## Command-line options

```text
markbridge INPUT OUTPUT [--from {gfm,commonmark}] [--to {commonmark,gfm}]
                        [--policy {fallback,strict}] [--json]
```

| Option | Meaning |
|---|---|
| `INPUT` | Source Markdown file. |
| `OUTPUT` | Path where converted Markdown is written. |
| `--from` | Source profile. Default: `gfm`. |
| `--to` | Target profile. Default: `commonmark`. |
| `--policy` | `fallback` records degradation; `strict` rejects unsupported lossy constructs. |
| `--json` | Print the conversion report as JSON. |

## Exit codes

| Code | Meaning |
|---:|---|
| `0` | Conversion completed successfully. |
| `1` | Input file was not found. |
| `2` | Invalid command-line arguments. |
| `3` | Strict policy rejected an unsupported construct; no output file was written. |

## Diagnostic report

Each adaptation event can include:

- `rule`: the rule that handled the construct, such as `strikethrough` or `task_list`.
- `location`: the AST path of the relevant node.
- `source_syntax`: the source Markdown syntax pattern.
- `target_representation`: how it is represented after fallback.
- `level`: event severity, such as `loss`.
- `policy`: the policy used for that conversion.

Example human-readable event:

```text
[loss] adapt: Strikethrough markup removed; text kept as plain content.
@ $.blocks[1].c[6] (Strikeout)
```

## Testing

Run the complete test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The current suite contains 17 tests.

## Known limitations

- After Pandoc parsing, a manually typed Unicode `☐` or `☒` inside a list has the same AST shape as a parsed GFM task marker. MarkBridge therefore cannot reliably distinguish it from original task-list syntax.
- The explicit adaptation rules currently cover strikethrough and task lists in the GFM to CommonMark direction. Other syntax differences rely on Pandoc's selected reader and writer.
- A fallback conversion is not semantically lossless. Visible text or markers may be preserved while the original formatting or interactive meaning is lost.

## Project structure

```text
MarkBridge/
├── markbridge/
│   ├── __init__.py
│   ├── adapt.py        # AST adaptation rules and strict-mode error
│   ├── cli.py          # Minimal command-line interface
│   ├── diagnostics.py  # Events and conversion reports
│   ├── pipeline.py     # Parse, adapt and write pipeline
│   └── profiles.py     # Supported Markdown profiles
├── fixtures/           # Sample Markdown documents
├── tests/              # Automated pytest suite
├── docs/               # Feature matrix and project reports
├── pyproject.toml
├── requirements.txt
└── README.md
```

## AI assistance statement

AI tools were used for explanation, drafting assistance and test suggestions. All generated code and commands were reviewed, executed and understood by the student, and the submitted implementation is supported by the recorded test results and manual command-line demonstrations.
