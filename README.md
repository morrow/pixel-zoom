# Pixel art gallery

A small site for sharing high-resolution pixel art in albums. Visitors pick an album, then open any piece in a Google Maps–style viewer: scroll, pinch or double-tap to zoom up to 64×, drag to pan, and use the minimap to jump around. Pixels stay crisp squares at every zoom level.

**Publishing is just uploading files.** Each folder in `art/` is an album. Drop PNGs into it and the site rebuilds itself. There's no list to edit and nothing to install.

```
site.txt                          site title and description
art/
  islands/                        an album (the folder name is its link: #islands)
    album.txt                     album title and description (optional)
    island.png                    a piece
    island.txt                    title and description for island.png (optional)
    archipelago.png               a piece; with no .txt its title is "Archipelago"
  more-islands/
    album.txt
    ...
index.html                        the gallery and zoom viewer
.github/workflows/deploy.yml      rebuilds and publishes the site on every change
.github/scripts/build_gallery.py  scans art/, checks for mistakes, builds the site
```

## One-time setup

1. Create a new repository on GitHub (for example `pixel-art`). On a free account it must be public for Pages to work.
2. Upload everything in this folder. In the web UI, choose **Add file → Upload files** and drag the folder contents in. The `.github` folder is hidden on some computers. Make sure it comes along, because it's what builds the site.
3. Go to **Settings → Pages**. Under **Build and deployment**, set **Source** to **GitHub Actions**.
4. Open the **Actions** tab. If the first run happened before step 3 and failed, open it and click **Re-run all jobs**.
5. After a minute or two the site is live at `https://YOUR-USERNAME.github.io/pixel-art/`.

Then edit `site.txt` with your own title, and delete the sample albums.

## Publishing

All of this works on github.com. No Git knowledge needed.

**Add a piece to an album:** open the album's folder, choose **Add file → Upload files**, drag in PNGs, and commit. That's it.

**Create an album:** GitHub has no "new folder" button. Instead, open `art/`, choose **Add file → Create new file**, and type `my-album/album.txt` as the name. The slash creates the folder. Fill in the text (below), commit, then upload images into the new folder.

The site updates a minute or two after each commit. The **Actions** tab shows a green check when it's live, or a red ✗ with a plain-English reason if something's wrong.

## The text files

All three use the same simple format: one `Key: value` per line. Every file and every line is optional.

**site.txt** (repository root)
```
Title: Pixel art
Description: Tap any piece to zoom in on the details.
```

**album.txt** (in an album folder)
```
Title: Night markets
Description: Street scenes from a city that never sleeps.
Cover: lantern-alley.png
Order: 1
```
- **Title** defaults to the folder name ("night-markets" → "Night markets").
- **Cover** is the image shown on the album card. It defaults to the newest piece.
- **Order** pins albums to the front, lowest number first. Albums without it follow, most recently updated first.

**<image name>.txt** (next to the image, same name: `lantern-alley.png` → `lantern-alley.txt`)
```
Title: Lantern alley
Description: Every lantern has a different pattern. Zoom in.
Artist: Terry
Date: 2026-12-10
```
- **Title** defaults to the file name ("lantern-alley" → "Lantern alley").
- **Date** defaults to the day the image was first committed. Within an album, newest pieces come first.

A long description can continue onto the next lines. A file with no `Key:` lines at all is read as title on the first line, description on the rest.

## Links

- Album: `https://YOUR-USERNAME.github.io/pixel-art/#night-markets`
- Piece: `https://YOUR-USERNAME.github.io/pixel-art/#night-markets/lantern-alley`

Links come from folder and file names, so renaming a file changes its link. If there's only one album, the site skips the album list and opens it directly.

## Exporting art

- **Use PNG** (GIF and WebP also work). JPEG smears pixel edges. JPEGs are shown, but the build warns about them.
- **Export at 1× scale**, one image pixel per art pixel. The viewer does the scaling. An 8× upscaled export has 64 times the pixels, loads slower, and makes the pixel grid wrong.
- Images up to about 8,000 px on a side work well. The build rejects files over 50 MB, and GitHub blocks anything over 100 MB.
- For big pieces, add a smaller copy named `<name>-thumb.png` (like `lantern-alley-thumb.png`). The gallery uses it for the card, and it isn't shown as a separate piece.
- Stick to letters, numbers and hyphens in file and folder names. They become links.

## What the build checks

Every commit is checked, and the reason shows in the Actions tab:

- Images sitting directly in `art/` instead of an album folder (skipped, with a warning)
- Folders nested inside albums (skipped, with a warning)
- Non-image files, or JPEGs (warning)
- Files over 50 MB (the build fails, so nothing broken goes live)
- A `.txt` that doesn't match any image name, usually a typo (warning)
- A `Cover:` that doesn't match an image, or an `Order:` that isn't a number (warning)
- Empty album folders (hidden, with a warning)

## Letting others publish

- **Settings → Collaborators → Add people** gives someone write access. They follow the same steps above.
- To approve everything before it goes live, add a branch protection rule (**Settings → Branches**) on `main` that requires a pull request. Collaborators' uploads then wait for your review, and the build checks each one before you merge.
- Write access covers the whole repository, including `index.html`. Pull-request review is the simplest way to keep that in check.

## Things to know

- Anything shown in a browser can be saved by a visitor. If that matters, publish a reduced master and keep originals offline, or add a signature to the art.
- Git keeps every version forever. Deleting an image removes it from the site but not from the repository's history.
- GitHub Pages limits: the published site can be up to 1 GB, with a soft limit of 100 GB of bandwidth a month.

## Previewing locally

```
python3 .github/scripts/build_gallery.py --out _site
python3 -m http.server -d _site
```

Then open http://localhost:8000. Run the script without `--out` to only check for problems.

## Viewer controls

| Action | Mouse / trackpad | Touch | Keyboard |
| --- | --- | --- | --- |
| Zoom | Scroll, pinch, double-click (shift: out) | Pinch, double-tap | `+` / `-` |
| Pan | Drag | Drag | Arrow keys |
| Fit / actual size | Fit, 1:1 buttons | Fit, 1:1 buttons | `0` / `1` |
| Pixel grid | # button | # button | `G` |
| Previous / next piece | ‹ › buttons | ‹ › buttons | `[` / `]` |
| Back to album | ← button | ← button | `Esc` |
