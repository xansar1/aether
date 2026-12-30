# Aether 07

[![The car comes apart into its pieces, then drives on the circuit](docs/film.gif)](https://aether-rho-ruddy.vercel.app)

**[Open the live page](https://aether-rho-ruddy.vercel.app)** (best on a computer)

Built with Next.js, React Three Fiber and Blender, with help from AI.

One page about a racing car that does not exist. Scrolling plays a film: the air goes over the car, the car comes apart into 23 pieces and closes again, you sit in the cockpit, wait for the start lights and drive. Scrolling back plays it backwards.

## Start

```bash
npm install
npm run dev
```

Open http://localhost:3000.

## Where things are

| File | What it does |
| --- | --- |
| `app/page.tsx` | All the text |
| `app/components/3d/story.ts` | The film: cameras, when each part moves, day and night, speed |
| `app/components/3d/Car.tsx` | The car, its wheels and the display on the steering wheel |
| `app/components/3d/Air.tsx`, `air.json` | The lines of air, measured on the model |
| `app/components/3d/Track.tsx` | The circuit: road, stands, pits, sky and start lights |
| `app/components/3d/asphalt.ts` | Draws the asphalt once, on the graphics card |
| `app/components/3d/Render.tsx` | The motion blur: the circuit is smeared, the car stays sharp |
| `app/components/3d/Scene.tsx` | Light, camera and the names of the parts |
| `app/components/Experience.tsx` | Turns the scroll position into a place in the film |

To change a camera, edit `WIDE` in `story.ts`. `at` is the section, counted from 0.

## The car

The model was made for this project with `models/aether-07.py`, a Python script for Blender. No downloaded model is used, and there are no team names or logos. To build it again, give the script a font file for the lettering (Anybody, `.ttf`):

```bash
pip install bpy
python models/aether-07.py Anybody.ttf
npx @gltf-transform/cli optimize car.glb public/models/aether-07.glb --compress meshopt --texture-compress false --simplify false --join false --flatten false --palette false --instance false
```

## The circuit

The buildings, fences and trees come from `models/track.py`. The sky, the crowd and the boards are painted by `models/track-pictures.py`. Nothing is downloaded from elsewhere.

```bash
pip install bpy numpy pillow
python models/track-pictures.py Anybody.ttf public/track
python models/track.py track
npx @gltf-transform/cli optimize track.glb public/track/track.glb --compress meshopt --texture-compress false --simplify false --join false --flatten false --palette false --instance false --prune-attributes false
```

## Good to know

- A browser without WebGL shows a picture of the car and keeps all the text.
- With "reduce motion" switched on, the car follows the scroll without extra movement.
- The fonts are Anybody and Instrument Sans (SIL Open Font License), installed from npm.
