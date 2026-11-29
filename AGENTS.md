# AGENTS.md - rules for working on this project

## Delivery rule (mandatory, every change)
Every time the project is modified, the delivery MUST contain (paths relative to the project root, i.e. the folder that holds AGENTS.md, without any wrapping folder):
1. A zip with all edited/created files, each at its correct path relative to the project root (this folder), even if only one file changed (documentation included), so it can be unzipped straight over the project.
2. A list of `rm` commands for files that must be deleted because of the change (write "none" if nothing to delete).
3. This AGENTS.md is updated when the rules or the project structure change.

## Project
Music video "space race" (song: eborts.mp3, 130 BPM, 351 s). Python (numpy, opencv-python, Pillow) + ffmpeg.
Every animation is a stateless function of time t. Internal render 1280x720, upscaled to 1920x1080 by ffmpeg.

Layout (project root = this folder)
- assets/ : source images used by the code (flying_character.png, 2_Jardin/2.png)
- last.png : final frame of the original part (projet-2.mp4)
- proj/analyze_audio.py, audio_feat.npz : beat grid + bass/mid/high/rms per frame
- proj/make_sprite.py, hero.png : hero cut-out
- proj/core.py : sync helpers, camera, neon drawing, sprites, textures, bloom/post
- proj/things.py : hero, rivals (Krag, Zorp, Jelly, Bug), flames, planets, asteroids
- proj/scenes.py : race timeline (GAPS = rivals' distance to the hero), all environments/scenes (DIST_OFF = scenery offset used by v2 cutaways)
- proj/render.py : VERSION 1 frame dispatcher (single camera per section) + chunk renderer
- proj/render_v2.py : VERSION 2 (multi-shot race: hero / leader / duel / wide / close, gap radar HUD, off-screen markers). Outside the race (bars < 60 and >= 162) it calls render.py
- proj/render_v3.py : VERSION 3 = v2 shots + transitions between race sections (sweep, iris, cloud dissolve, wormhole warp, flare, whip pan; TRANS list) + obstacles (OBS list: boulders, spires, ice, plasma orbs, gates, blobs, slalom) that racers dodge or fly through (dodge()). Monkeypatches scenes.draw_actors to draw obstacles around the racers
- proj/runall.sh : renders + assembles v1  -> ../clip_final.mp4
- proj/runall_v2.sh : renders + assembles v2 -> ../clip_final_v2.mp4 (intro and outro chunks shared with v1)
- proj/runall_v3.sh : renders + assembles v3 -> ../clip_final_v3.mp4 (intro and outro chunks shared with v1)

## GitHub Action
- .github/workflows/generate-video.yml : manual workflow ("Run workflow"). Inputs: video_url (projet-2.mp4), music_url (eborts.mp3), version (v1 / v2 / v3 / both = v1+v2 / all = v1+v2+v3), retention_days.
  Steps: download inputs -> extract last.png from the video -> regenerate audio_feat.npz from the music -> proj/runall.sh and/or proj/runall_v2.sh -> upload clip_final.mp4 / clip_final_v2.mp4 as an artifact.
- requirements.txt : Python dependencies (ffmpeg is installed by the workflow). .gitignore ignores renders and inputs.
- The timeline (bars, GAPS, scenes) is tuned for the original song and video; other inputs will render but won't be in sync.

## Commands
    cd proj
    python3 render.py sheet test.png 100 150 230          # v1 preview frames at those seconds
    python3 render_v2.py sheet test2.png 100 150 230      # v2 preview frames
    ORIG=/path/projet-2.mp4 MUSIC=/path/eborts.mp3 ./runall.sh      # v1 (~12 min on 1 CPU)
    ORIG=/path/projet-2.mp4 MUSIC=/path/eborts.mp3 ./runall_v2.sh   # v2 (~8 min extra if v1 chunks exist)
    python3 render_v3.py sheet test3.png 143.5 227.1 250.8          # v3 preview frames
    ORIG=... MUSIC=... bash ./runall_v3.sh                           # v3 (~10 min extra if v1 chunks exist)

## Conventions
- Shell scripts are always invoked with `bash script.sh` (zip delivery and git may not keep the executable bit).
- Keep v1 code paths working so both videos can be compared; new behaviour goes in new files/options.
- Times are in bars: T(bar) = 0.06 + bar * 1.846 s. Race starts bar 60, finish bar 162.
