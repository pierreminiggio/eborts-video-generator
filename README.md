# Space race music video - generator code
Python (numpy, opencv-python, Pillow) + ffmpeg. Every animation is a stateless function of time t.

- proj/analyze_audio.py : audio features (130 BPM beat grid, bass/mid/high/rms) -> audio_feat.npz (included).
  Needs ../a.wav: ffmpeg -i eborts.mp3 -ac 1 -ar 22050 a.wav
- proj/make_sprite.py : cuts the hero out of assets/flying_character.png -> proj/hero.png (included)
- proj/core.py : sync helpers, camera, neon drawing, sprites, textures, bloom/post
- proj/things.py : hero, 4 rivals (Krag, Zorp, Jelly, Bug), flames, planets, asteroids
- proj/scenes.py : race timeline (gaps/ranking) and all environments/scenes
- proj/render.py : frame dispatcher, camera shots, cuts, chunk renderer
- proj/runall.sh : full render + assembly

Run:
    pip install numpy opencv-python pillow
    cd proj
    python3 render.py sheet test.png 100 150 230 300      # preview frames at those seconds
    ORIG=/path/projet-2.mp4 MUSIC=/path/eborts.mp3 ./runall.sh   # ~12 min on 1 CPU
Internal render 1280x720, upscaled to 1920x1080 by ffmpeg. last.png = final frame of projet-2.mp4.
