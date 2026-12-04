# Reverse Eon Wiki

The player guide to **Reverse Eon**, a Minecraft 1.20.1 Forge adventure mod.

**Read it at https://norimochimo.github.io/Reverse-Eon-Wiki/**

## Building it locally

```sh
python -m venv .venv
.venv/Scripts/pip install mkdocs-material pillow    # on macOS/Linux: .venv/bin/pip
.venv/Scripts/mkdocs serve                           # then open http://127.0.0.1:8000
```

## Where the pages come from

- **Written pages** are the Markdown files under `docs/`. Edit them directly.
- **Item pages** (`docs/items/`) and the icons (`docs/assets/icons/`) are generated from the mod's own files:
  names, descriptions, recipes and textures. Do not edit them by hand. With the mod's source checked out beside
  this repo, run:

  ```sh
  .venv/Scripts/python tools/gen_items.py ../reverse_eon
  ```

  Items drawn as 3D models in the game get icons rendered with the mod's own model renderers
  (`tools/render_geo.py` and `tools/render_model.py` in the mod's source); the renders are cached in
  `tools/.render_cache/`.

## Publishing

Every push to `main` builds the site and publishes it to GitHub Pages (`.github/workflows/deploy.yml`).
In the repository's settings, *Pages → Source* must be set to **GitHub Actions**.
