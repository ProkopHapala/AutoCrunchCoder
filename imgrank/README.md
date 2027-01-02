# imgrank — teach a small model your taste in images

Images are shown in 3-5 rows. A row is a rank (best on the top), the horizontal direction is an endless feed. The model puts each image to a rank; you compare neighbours and move up or down only what is wrong. The model learns from it at once and re-sorts everything ahead of you. Works for art as well as for scientific images (e.g. generated AFM images of molecules).

**[User guide](../docs/imgrank_user_guide.md)**: step by step on a real collection, where your ranking is saved, how to back it up, what happens in another folder.

## Start

```bash
python3 -m imgrank ~/Pictures/refs        # from the root of this repository, then open http://localhost:8377
```

First start downloads the vision model. Then the page opens at once and you can rank the first images after a few seconds, while the others are processed in the background (progress is in the header) and mixed into the part of the feed which you do not see yet. Images are taken in random order, so the first ones already represent the whole folder. Results are saved, later starts process only new images; an interrupted run continues where it ended.

**Launcher (Xfce and other desktops):** `imgrank/launch.sh [folder]` asks for a folder if none is given, finds a free port and opens the page in the browser. To have it in the menu, save this as `~/.local/share/applications/imgrank.desktop`, with the full path to your copy of the repository (`~` does not work there):

```ini
[Desktop Entry]
Type=Application
Name=imgrank
Comment=Rank images by your taste
Exec=/home/YOU/git/AutoCrunchCoder/imgrank/launch.sh %f
Icon=image-x-generic
Terminal=true
Categories=Graphics;
```

For one fixed collection write its full path instead of `%f`. Needs `zenity` and `curl`.

| `--model` | download | GTX 1650 | GPU memory | first guess of the ranking |
|---|---|---|---|---|
| `small` (default) | 1.5 GB | 30 images/s | 0.6 GB | similarity to words "beautiful, masterful" minus "ugly, low quality"; weak |
| `big` | 4.5 GB | 1.7 images/s | 1.7 GB | SILVA, trained on illustrations |

Your decisions do not depend on the model, so you can switch any time.

Needs `torch transformers safetensors sentencepiece scipy numpy Pillow` (tests also `pytest playwright`).

| Control | |
|---|---|
| `↑` `↓`, or drag up/down | better / worse. The image under the mouse is the selected one |
| `1`...`5` | put directly to this rank |
| wheel, `←` `→`, or drag sideways | scroll |
| `Home` `End`, `⇤` `⇥` | first / last images; the scrollbar covers all images |
| *Re-rank* | sort everything again by what the model has learned, not judged images first |
| `Space` | enlarge |
| *Zoom on hover*, `Z` | show the image under the mouse in its original size, or as large as fits the screen; ranking works as usual meanwhile |
| `X` | the image does not belong to the last selected tag; without a selected tag: hide the image |
| `U` | undo |

- Your move is a decision against all images visible at that moment: better than those in the lower rows, worse than those in the upper rows.
- Images which you looked at (over 1 s) and scrolled past without moving count as weak agreement (0.2 of a decision).
- Ranks are equal parts of the current selection. An image which you placed stays where you put it (blue dot) as long as you use the same tags and number of ranks; elsewhere the model decides, using what it learned.
- *You corrected x %* should decrease as the model learns. It is a flattering measure, because you see the model's opinion before you decide.

Click the folder name in the upper left corner to open another folder; *Quit* ends the program.

## Tags

One image has several tags. Click tags to select images which have all of them; the numbers show what remains.

- **Found**: what the model recognized from the built-in dictionary [tags.txt](tags.txt) (editable), and names of folders.
- **My tags**: your own list for this collection. Press `☆` next to a found tag, use *Edit list…*, or type into the filter something what is not there and press *Look for*. `spacecraft = spaceship in space` gives the model a better description. *(no category)* shows what your list does not cover.

Tags are guesses: strong matches are reliable, weak ones often not. `X` corrects them.

## Saved rankings

*Save ranking...* remembers the ranks of all images which you moved or looked at in the current selection (images you have not seen are not included).

- The model is fitted to every saved ranking from then on, more strongly than to images you only scrolled past, and also when you later rank the same images differently. *Model agrees x %* shows how well it reproduces the ranking by itself.
- Saved images keep their ranks when you rank the selection again; what you move later moves.
- Click it in the *Saved* tab to put the images back to the saved ranks. It replaces your later moves in that selection; `U` takes it back.
- Saving under the same name replaces the older version. `✕` deletes it, then the model stops using it.

## Use the learned taste in another folder

```bash
python3 -m imgrank ~/Pictures/refs --export-taste my_taste.npz
python3 -m imgrank ~/Pictures/generated --import-taste my_taste.npz
```

Or *Export taste* / *Import taste…* in the header of the page; several imported tastes are mixed with weights set in the tab *Saved*. The file (0.1 MB) contains only a compiled formula for the score, not the judged images or comparisons. It works on completely different images and on another computer. Details in the [user guide](../docs/imgrank_user_guide.md#what-happens-in-a-different-folder).

## Results

```bash
python3 -m imgrank ~/Pictures/refs --export dragons.csv --tag dragon     # criterion, path, score, std, percentile, user_rank, judged, tags
```

For good/bad examples for training take e.g. percentile above 75 and below 25.

## Star ratings

```bash
python3 -m imgrank ~/Pictures/refs --stars stars.csv        # columns path,stars   or .json {"dragon/a.png": 4, ...}
```

Uses the stars as a starting point, and prints how the first guess correlates with them.

## AFM and other scientific images

```bash
python3 -m imgrank afm_images --criteria realistic,correct --features vec.npz
```

- `--criteria` ranks several things independently: an image can look realistic and show a wrong molecule.
- `--features` takes vectors from your own network instead of SigLIP2: `np.savez('vec.npz', names=paths_relative_to_root, X=vectors, prior_correct=-error_vs_simulation)`. `prior` or `prior_<criterion>` is the first guess of the ranking (higher = better) and is optional.
- Without your own network use `--prior none`: the general first guess means nothing for AFM.
- 16-bit and float images are stretched from min to max.

## How it works

| File | Role |
|---|---|
| `taste.py` | the model: Gaussian process on comparisons. General taste + corrections valid only for similar images + weight of the first guess |
| `features.py` | SigLIP2 vectors and text search, [SILVA](https://github.com/Jannchie/silva) score |
| `ranker.py` | collection, tags, log, feed (not judged and uncertain images first), export |
| `server.py`, `index.html` | local web page; accessible only from this computer |

Everything is saved in `<root>/.imgrank/`, your images are never changed. `log.jsonl` contains all your decisions as plain text; **back up this file**, the rest can be computed again (except `categories.txt` with your categories). Every opened folder is a separate collection with its own ranking and its own learned taste, unless you import one. Images are identified by content, so you can rename and move them.

Tests: `python3 -m pytest tests/test_imgrank.py -s` (math, simulated user), `tests/test_imgrank_ui.py` (page in Chrome), `tests/test_imgrank_models.py` (real networks).
