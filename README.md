# Nebula

A photograph of the Orion Nebula that you can zoom into, a very long way.

Live: https://workszop.github.io/nebula/

Scroll, pinch or hold "Zoom in". The picture stays one continuous image from
the whole nebula down to ground level on a planet inside it, about 800 million
times closer.

## How it works

- `index.html` is the whole app: a Canvas 2D viewer with no build step. It also
  runs when opened as a local file.
- `layers/` holds 14 pictures. Each one sits on a rectangle of the one before
  it, and all of them are drawn every frame with soft edges, so there is no cut
  between them. `layers/manifest.js` lists the rectangles.
- `tools/` holds the Python scripts that cut, colour-match and pack the layers.
  They need the source pictures, which are not in this repository.

## Credits

- Photograph: NASA, STScI, Caltech/IPAC (Orion Nebula, M42), from
  https://science.nasa.gov/mission/roman-space-telescope/first-images/
- Everything past the photograph's own resolution is generated imagery. The
  prompts are in `img/prompts.md`.
