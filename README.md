# Jayden Huang — portfolio

Personal portfolio site, live at https://jaydenhuang8.github.io/portfolio_site/

Plain HTML/CSS/JS, no build step. GitHub Pages serves it straight from the repo root.

## Structure

```
index.html                 home: hero, about + research, projects, experience, skills, contact
projects/llm-memory/       language model memory project (Dec 2026)
projects/lol-2022/         League of Legends 2022 case study
assets/css/style.css       all styles (light + dark theme)
assets/js/sky.js           painted-sky crossfade on scroll + theme toggle
assets/sky/*.webp          painted backgrounds: day, golden, sunset, night (1920 + 960 wide)
assets/sky/paint_scene.py  the script that paints them
```

## How the sky works

The four backgrounds share the same clouds, buildings and power lines, so crossfading between them looks
like time passing. In light mode, scrolling the page moves from afternoon to night. Dark mode starts at sunset.

## Repainting the sky

```
pip install cairocffi numpy opencv-python pillow
python assets/sky/paint_scene.py day day.png      # also: golden, sunset, night
```

Then convert to WebP (1920 and 960 wide) and replace the files in `assets/sky/`.
