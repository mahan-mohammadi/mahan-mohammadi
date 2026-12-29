# Profile README bundle

## Files
- `README.md` — profile content; copy to the `mahan-mohammadi/mahan-mohammadi` repository root.
- `.github/workflows/update-readme.yml` — daily, push, and manual workflow.
- `scripts/update_readme.py` — fetches public repository metadata and language byte counts.
- `assets/black-hole.gif` — generated 48-frame looping ASCII-inspired accretion disk.
- `scripts/generate_black_hole.py` — regenerates the GIF with Pillow.
- `requirements.txt` — Python dependency for the updater.

## Install
Copy the files into the repository, preserving paths. Then enable Actions and ensure the repository's
Actions settings allow the `GITHUB_TOKEN` to have read/write access to repository contents.
The workflow uses `GITHUB_TOKEN`; no personal access token or paid service is required.

For local regeneration of the GIF:
```bash
python -m pip install Pillow
python scripts/generate_black_hole.py
```

For local README refresh:
```bash
python -m pip install -r requirements.txt
GITHUB_TOKEN=... python scripts/update_readme.py
```

The API script counts stars across non-fork, non-archived public repositories owned by the account.
Language percentages are aggregated by bytes across those repositories. GitHub's public API returns
up to 100 repositories here; if the account ever exceeds 100, add pagination.
