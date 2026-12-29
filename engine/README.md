# How this page is made

There is no stock art here and no game engine. The city, the person and the light are worked out from numbers by two small C programs in this folder.

### 1. A city with a power grid

<img src="../assets/render/making-city.avif" width="100%" alt="The same view of the city four times: without power, only the lights, every light in the colour of its switch, and the finished picture">

`town.py` lays out the streets, towers, signs and lamps. Every light in the city hangs on one of 30 switches. `city.c` follows rays of light through it and films everything at once: with power, without power, and with only his lamp.

From the top left: the city without power, the lights alone, which light hangs on which switch, and the finished picture.

### 2. Someone with a lamp

<img src="../assets/render/making-person.avif" width="100%" alt="The person four times: a skeleton of dots and lines, the finished shape in rainbow colours, painted in city light, and painted in the light of his lamp">

`person.c` starts with a handful of joints. The coat and the scarf are real cloth: a net of small weights that hangs, swings and folds in the wind. `person.py` paints the result with flat colours and lines, like a drawing. The same movement is painted twice, once in city light and once in the light of the lamp.

### 3. Cut together

`shots.py` films every place on the page: the pharmacy, the crossing, the canal, the train, the sunrise. `../tools/look.py` cuts the pictures together, sets the words and draws everything that moves. When the power goes out, the page only switches between two pictures, one street at a time. That is why a 16 second scene is about one megabyte.

If your GitHub is in light mode, you see the same city in the morning.

### 4. The year is real

One building for every week, one lit window for every contribution. GitHub's own servers draw it again every morning.

### 5. The project cards are recordings

`../demos/` holds what the real programs did when I ran them: the sudoku solver's wrong turns, the crashes of the Raft servers, the training run of the small GPT. `../tools/demos.py` draws them.

## Try it

```
pip install numpy pillow opencv-python-headless fonttools brotli skia-python
cd engine
npm install @fontsource/saira-extra-condensed @fontsource/dela-gothic-one @fontsource/zen-antique @fontsource/yuji-boku @fontsource/rocknroll-one
python3 shots.py roof him      # the scene at the top, about 20 minutes on two processor cores
python3 ../tools/look.py hero  # cut it together
```

You need `gcc`. Without names, `shots.py` films everything. The fonts are listed in `../tools/fonts/LICENSES.txt`.

## The other look

Before this night, the page was a desert. It is still here, in the `desert` branch. **Actions → change the look → Run workflow** brings it back, and the same button brings the city back.
