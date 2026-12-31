# Pandoc baseline comparison

Generated with Pandoc 3.13.

Direct Pandoc conversion is compared with MarkBridge fallback conversion. The `strict` column shows whether MarkBridge rejects the construct.

| Construct | Direct Pandoc to CommonMark | MarkBridge fallback | MarkBridge events | Strict policy | Output relation |
|---|---|---|---|---|---|
| strikethrough | `This is <s>removed</s> text.` | `This is removed text.` | `strikethrough:loss` | rejected | different output |
| checked task | `- ☒ Done` | `- ☒ Done` | `task_list:loss` | rejected | same visible output |
| unchecked task | `- ☐ Todo` | `- ☐ Todo` | `task_list:loss` | rejected | same visible output |
| code block | `~~literal~~` | `~~literal~~` | `none` | accepted | same visible output |

## Interpretation

MarkBridge does not claim that every converted document must differ from direct Pandoc output. For task lists, Pandoc may already preserve the visible Unicode marker. MarkBridge adds explicit policy behaviour, machine-readable loss events, AST locations and a strict conversion path that stops instead of producing a lossy file.

Code-block content is not treated as a GFM construct because its markers are stored as literal code text rather than semantic AST nodes.
