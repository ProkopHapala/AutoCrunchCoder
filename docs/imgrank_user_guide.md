# imgrank user guide — ranking a real collection

Step-by-step guide on one example: a folder of inspiration art, `~/bakY700/Graphic/Inspiration/2D_stuff` (1040 files, 908 different images in 25 subfolders). For a list of all controls and options see [imgrank/README.md](../imgrank/README.md).

The goal: teach a small model which images *you* like, and get out a sorted collection, e.g. good and bad examples for training of a LoRA.

## 1. Start

```bash
cd ~/git/AutoCrunchCoder
python3 -m imgrank ~/bakY700/Graphic/Inspiration/2D_stuff
```

Open <http://localhost:8377>. The opened folder is shown in the upper left corner and in the title of the browser tab. Click it to open another folder: choose a recent one, write a path, or *Browse…*. The first images can be ranked after a few seconds, the rest is processed in the background (about 40 s for this folder on GTX 1650). **Quit** in the upper right corner ends the program (or `Ctrl+C` in the terminal, or closing the terminal window). Closing only the browser tab does not end it. Every decision is written to disk immediately, there is no need to save before closing.

After an update of the code (`git pull`) the running program is still the old one. When you reload the page, the button *Restart to update* appears.

## 2. Choose what to rank

Click tags in the left panel, e.g. *dragon* (48 images). More tags select images which have all of them. Without tags you rank the whole collection.

It is practical to have your own short list (*My tags → Edit list…*). In this example:

```
warrior, creature, dragon, nymph, elf, princess, drawing, painting, photo, 3D-render, face, figure, concept-art, action, serenity, fortress
```

The model finds these in all images by itself. If an image does not belong there, point at it and press `X`.

## 3. Rank

Rows are ranks, 4 = best. Scroll with the wheel, compare neighbouring rows, and move only what is wrong: `↑` `↓`, drag, or a number `1`–`4`. What you look at and leave counts as agreement, so do not scroll slowly past images which you have not judged. Images which were visible for less than about one second do not count, so you can jump with the scrollbar, `Home` and `End`; the scrollbar covers all images of the selection.

A move sorts again the images to the right of the visible part. **Re-rank** in the header sorts everything and returns to the start, with images not judged yet first.

## 4. Save the ranking

Press **Save ranking…** and give it a name. It keeps the ranks of all images which you moved or looked at in the current selection. In the example, saving without any tag gave the ranking *all images* with 901 images in 4 ranks.

| | individual moves | saved ranking |
|---|---|---|
| on disk | yes, immediately | yes |
| after ranking the same images again | newer move replaces the older one | stays, and the model is still fitted to it |
| images which you only looked at | may change rank | keep their rank |
| can be put back | only by `U`, step by step | any time, click it in the *Saved* tab |

Each selection is saved separately: *all images* does not contain your ranks from the selection *dragon*. Select *dragon* and save it too.

## 5. Get the results

```bash
python3 -m imgrank ~/bakY700/Graphic/Inspiration/2D_stuff --export dragons.csv --tag dragon
```

| criterion | path | score | std | percentile | user_rank | judged | tags |
|---|---|---|---|---|---|---|---|
| taste | TEMP/63308_1133870385.jpg | 4.389 | 0.945 | 100.0 | 4/4 | 1 | TEMP; dragon; snake; dinosaur; castle; fortress |
| taste | TEMP/165850_1185904127_large.jpg | 4.0 | 0.924 | 97.9 | | 1 | TEMP; dragon; monster; demon; ... |
| ... | | | | | | | |
| taste | TEMP/397.jpg | -6.646 | 1.293 | 0.0 | | 1 | TEMP; dragon; demon |

- `score`, `std`: score by the model and its uncertainty; `percentile`: position within the exported selection, 100 = best
- `user_rank`: your last move of this image, empty if you never moved it; `judged`: 1 if you moved it or looked at it

Without `--tag` the whole collection is exported.

## Where is my ranking?

In the hidden folder `.imgrank` inside the folder which you opened (file manager: `Ctrl+H`):

```
~/bakY700/Graphic/Inspiration/2D_stuff/.imgrank/
├── log.jsonl         # ALL your work: moves, saved rankings, corrected tags      <- back up
├── categories.txt    # your list of tags                                         <- back up
├── tastes/           # tastes imported from other folders
├── index.json        # which file is which image        ┐
├── vec_*.npz         # image vectors (embeddings)       │ computed again if missing
└── thumbs/           # previews                         ┘
```

`log.jsonl` is plain text, one event per line, new ones are added at the end. A saved ranking is one line (shortened):

```json
{"time": "2026-12-30T01:41:28", "type": "save", "criterion": "taste", "name": "all images", "sel": [], "of": 4, "ranks": {"662a3de7348dacc2": 4, "ba34cb6ea9f76ba0": 1, "...": 2}}
```

`sel` = selected tags (empty = all images), `of` = number of ranks, `ranks` = image → rank. An image is identified by a hash of its content, `index.json` translates it to a path. Renaming and moving images inside the folder is therefore safe; editing an image makes it a new one.

List saved rankings and make a backup:

```bash
cd ~/bakY700/Graphic/Inspiration/2D_stuff/.imgrank
grep '"type": "save"' log.jsonl | cut -c1-200
cp log.jsonl ~/Documents/imgrank_2D_stuff_log.jsonl
```

To restore the backup, stop the program and copy the file back.

## What happens in a different folder?

There are two different things:

| | what it is | shared between folders? |
|---|---|---|
| **embedding** | 768 numbers which describe an image, from the pretrained network SigLIP2. It is never changed by your ranking | the same network everywhere |
| **learned taste** | which directions in this space you like; computed from `log.jsonl` in a fraction of a second to seconds | every opened folder has its own; can be exported and imported |

- **A different folder starts from zero**, with the weak first guess ("beautiful" against "ugly"), until you import a taste (below). When you open `2D_stuff` again, everything is there.
- The folder must be exactly the same. Its subfolder `2D_stuff/Creature` or its parent `Inspiration` is a different collection.

### Take your taste to other images: export / import

On the page: **Export taste** in the header downloads a small file (0.1 MB). In the other folder: **Import taste…**. The images there are re-sorted at once.

The same from the command line:

```bash
python3 -m imgrank ~/bakY700/Graphic/Inspiration/2D_stuff --export-taste ~/my_taste.npz
python3 -m imgrank ~/Pictures/generated --import-taste ~/my_taste.npz      # needed only once, the folder remembers it
```

- The file can be sent by e-mail and used on another computer, on completely different images.
- What you rank in the new folder is learned on top of the imported taste. The original folder does not change. To carry it further, export again: the new file contains both.
- More tastes can be imported, e.g. from two folders or from a colleague. The model uses their weighted average; set the weights by the sliders in the tab *Saved* (0 = not used). `✕` removes one; your own ranking stays.
- Averaging is exact, because the score is linear in `w`, `b` and `a_k`. Tastes are first scaled to the same spread of scores in the opened folder, otherwise the one learned from more images would win.
- It transfers what the model has *learned*. Named saved rankings, moves and tags belong to the original images and are not transferred.
- Both folders must use the same `--model` and `--prior`; otherwise the import is refused with an explanation. With `--features` it is up to you that the vectors come from the same network.

**What is in the file.** Not the judged images, their vectors or your comparisons, but a formula compiled from them, which gives the score of any image with vector `x`:

```
score(x) = w.x + b*first_guess(x) + sum_k a_k exp(-g_k |x - C_k|^2)
```

- `w` (768 numbers) is the general taste: one direction in the space of images.
- `C_k` are 32 representative points (centers of clusters of the judged images) for taste which differs between topics.
- A center is an average of similar images. If you judged only a few images, it can be the vector of a single one, which says roughly what is in it.

**How well does it work?** In the example collection the model was trained on 2/3 of the images and tested on the user's corrections among the other 1/3, which it had not seen. It agreed in 81 % of pairs with the compiled formula as well as with all judged images; the first guess in 50 %. Expect less for images of a very different kind. The price of the small file is that the comparisons are not in it, so later ranking in the new folder can improve the model a bit less than if you ranked everything in one folder.

### Take everything to a parent folder

Images are recognized by content, so if the new folder contains the already ranked images, you can copy the whole work including moves and saved rankings. With the program stopped:

```bash
cd ~/bakY700/Graphic/Inspiration
mkdir .imgrank                                            # if it already exists, it has its own log: do not overwrite it
cp 2D_stuff/.imgrank/{log.jsonl,categories.txt} .imgrank/
cd ~/git/AutoCrunchCoder && python3 -m imgrank ~/bakY700/Graphic/Inspiration
```

From this moment the two collections are independent.

## Is it learning?

- *You corrected x % of the last n* in the header should decrease when you go through **new** images. This is the number to watch.
- *Model agrees x %* at a saved ranking tells only that the model can reproduce what it was fitted to. A high number (99 % in the example) does not prove that it will rank new images well.
- With few images the ranks are relative: rank 4 is the best part of the current selection (about 10 % until you decide otherwise), not an absolute quality.
