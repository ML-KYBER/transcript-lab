# Word files with the standard library

## Context

The job ends in a Word file, often one that should look like the transcript it replaces. A `.docx` is a zip of XML parts.

## Decision

Read and write it with `zipfile` and a little XML, without a document library. Keep every part of the template and replace the body.

## Consequence

No extra dependency, and the header and styles of a template survive. Only the simple structure of a transcript is handled, and reading a `.docx` relies on pattern matching rather than a full XML parser.
