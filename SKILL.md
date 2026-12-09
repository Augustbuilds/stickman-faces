---
name: stickman-faces
description: Make vertical stick-figure shorts with an expressive office cast, a dark set, white line art, amber accents, sound-led timing and no dialogue.
---

# Stickman Faces

Tell one small, true-feeling idea about work and life in under 35 seconds, with no voice. The faces carry the acting: tired lids, star eyes, a wide-eyed realisation, a smug grin. Bodies stay simple white sticks on a dark, densely dressed office set with a thin ground line; only the hero, Pip, has a beating red heart.

## Acting and camera

Stage every action with anticipation before it and follow-through after it: crouch before a jump, overshoot and settle, squash on landing. Give each character their own rhythm so nothing moves in sync, and stagger reactions by a fraction of a second. Stay wide with a slow drift, and push in towards 2x only on the emotional beats. Keep the frame full and the scene visible from the first frame. Put one top caption in white with a single amber key word, let sound effects lead over light music, and end on a heavy word-by-word serif line held for two seconds, never a fade to black. Show no numbers or amounts.

## Build it

Build with the renderer in [engine/](engine/README.md): write a story as a Python file (timeline, camera, scene, captions, sound cues) and render it to a 1080×1920, 30 fps MP4 mastered to -16 LUFS. Start from [the story template](engine/stories/_template.py) and use the Office Cast rather than drawing new characters.

## Before you ship

- The idea reads with the sound off, from the faces alone.
- Nobody moves in sync, and every action has anticipation and follow-through.
- There is one caption with one amber key word, and no numbers or amounts on screen.
- The final line is held for two seconds, with no fade to black.
- The render is 1080 × 1920 at 30 fps, mastered to -16 LUFS.

## Prompts

Deliver each scene prompt as branded JSON with brand, author, flavour, title and prompt fields. Keep the flavour set to "Stickman Faces" and give each new example its own title. See [Missed Calls](examples/missed-calls/missed-calls.json).
