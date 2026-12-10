# Patch notes (#/patchnotes)

Every WildStar patch note from 2014 to 2017, taken from the WildStar wiki on Fandom
(<https://wildstar.fandom.com/wiki/Patch_notes>, CC BY-SA 3.0), shown on Datacube under `#/patchnotes`.

Rebuild `web/public/patchnotes.json` (needs python3 and pandoc, and network access to wildstar.fandom.com):

    sh pipeline/patchnotes/build.sh

- `fetch.py` downloads the wikitext of every patch page via the MediaWiki API, plus the overview page
  (it also lists the 21 early 2014 patches that have no page; the site shows them as "no notes").
- `build_md.py` turns it into Markdown: one page per patch, topic pages (every section with the same
  heading across all patches, e.g. Warrior, Genetic Archives) and a keyword index of all wiki links.
  Without `--keep-wikilinks` the result is a standalone Markdown wiki.
- `build_json.py` converts that to HTML in one JSON file, rewrites links to Datacube routes, keeps only
  plain formatting tags and marks wiki links as `#/w/<page>`. The page (`PatchNotes.svelte`) links those
  to the Datacube entry of the same English name and shows its German/French name; others become text.

The text is CC BY-SA 3.0; every patch page carries its source, revision and licence note.
