# How this page is made

There is no stock art and no game engine here. The desert, the planet, the rover and the light are all worked out from numbers by the small C program in this folder.

### 1. The wind builds the dunes

<img src="dunes.png" width="100%" alt="The finished dunes from above: long winding ridges of sand, bright where the sand is high">

`dunes.c` starts with a flat bed of sand and lets the wind move it, one small slab at a time: pick up, hop, land, slide. After a few hundred rounds the sand has gathered into long winding ridges, gentle on one side and steep on the other, the way real dunes do. This is the result, seen from above.

### 2. The sand gets smooth, the crests stay sharp

`terrain.py` turns that rough bed into a height map. It wraps around at its edges, which is why the film at the top of the page can loop without a cut.

### 3. A camera flies over it

<img src="../assets/render/kit-dusk.avif" width="100%" alt="The six-wheeled rover from the side at dusk, with crates on the back and a dish on the roof, in front of a giant ringed planet">

`engine.c` follows a ray of light for every point of every frame. It works out the shadows, the ripples, the haze, the dust behind the wheels, the rover (`rover.h`), the ringed planet, and the app screens standing in the sand (`screen.h`). The strings on Strum's screen are laid on top by `../tools/look.py` with the same curve the app uses, so they can move. The film is 360 frames long and takes about half an hour on two processor cores.

### 4. The year is real

`year.py` turns every day of commits into a pile of sand, parks the rover at today, and films it again each morning on GitHub's own servers.

### 5. The letters are cut into stone

`stone.py` carves the line by Miyamoto Musashi and passes a lamp over it.

### 6. The project cards are recordings

`../demos/` holds what the real programs did when I ran them: the sudoku solver's wrong turns, the crashes of the Raft servers, the training run of the small GPT. `../tools/demos.py` draws them.

## Try it

```
pip install numpy pillow
python3 engine/film.py stills air     # the aerial shots, a few minutes
```

You need `gcc`, and `ffmpeg` for the films. Fonts are listed in `../tools/fonts/LICENSES.txt`.
