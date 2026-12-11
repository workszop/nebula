# Nebula

A photograph of the Orion Nebula that you can zoom into, a very long way.

Live: https://workszop.github.io/nebula/

Scroll, pinch or hold "Zoom in". The picture stays one continuous image from
the whole nebula down to ground level on a planet inside it, about 800 million
times closer. It does not stop there: in the eye of one of the locals there is
a reflection of the photograph you started from, and zooming into that brings
you round to the start, as many times as you like.

## How it works

- `index.html` is the whole app: a Canvas 2D viewer with no build step. It also
  runs when opened as a local file.
- `layers/` holds 17 pictures, including a break in the clouds above the outpost.
  Each one sits on a rectangle of the one before
  it, and all of them are drawn every frame with soft edges, so there is no cut
  between them. `layers/manifest.js` lists the rectangles.
- The loop: the first picture is drawn once more inside the last one. When that
  copy fills the view, the camera moves to the same place in the real first
  picture, which changes nothing on screen.
- `tools/` holds the Python scripts that cut, colour-match and pack the layers.
  They need the source pictures, which are not in this repository.

## Credits

- Photograph: NASA, STScI, Caltech/IPAC (Orion Nebula, M42), from
  https://science.nasa.gov/mission/roman-space-telescope/first-images/
- Everything past the photograph's own resolution is generated imagery. The
  prompts are in `img/prompts.md`.
