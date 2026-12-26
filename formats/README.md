# Formats

This directory contains actionable format knowledge for maintaining bot files in this repository.

## Scope

`formats/` may contain:

- Verified platform schemas
- Repository-maintained templates
- Minimal representative examples
- Field mappings between formats
- Conversion notes and approved format decisions
- Small provenance manifests for GitHub-maintained files

`formats/` is not a second character library or a mirror of an external archive.

## Repository boundaries

- `library/` contains maintained bot, character, and project records. Standalone bots belong in `library/Standalone/`.
- Existing project and platform output directories contain generated or deployable packages where applicable.
- External archives contain broader source material and history. They should not be copied into GitHub without a specific repository purpose.

## Provenance

When external material informs a GitHub file, record a plain reference in `manifests/` when useful. References may identify an Obsidian note title or a Smartdisk path. Do not copy credentials, disk-key URLs, private access tokens, or assumed access instructions into the repository.

A provenance reference identifies a source. It does not automatically make the source canon, and it does not replace review of the source.

## Platform folders

Use confirmed platform names for platform-specific folders. Do not create or retain placeholder names such as `site-a` or `site-b` once Jo confirms the applicable platforms.

Keep platform variants distinct unless Jo explicitly approves a merge. A platform derivative is not automatically an authoritative original or shared canon.

## Change policy

Preserve originals and source distinctions. Flag contradictions, missing information, and uncertain classifications instead of silently reconciling them. Jo approves repository changes and decides what becomes approved or canonical.

This directory should grow only when a format document serves a clear GitHub maintenance or generation purpose.
