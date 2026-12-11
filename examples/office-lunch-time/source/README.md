# Office Lunch Time: the code behind it

The code that made this short, shared as reference:

| File | What it holds |
|---|---|
| [story_standup_v4.py](story_standup_v4.py) | The scenes: the night office, the cast's poses and faces, the sticky note, the camera and the captions |
| [audio_standup_v4.py](audio_standup_v4.py) | The sound: the droning meeting, snores, marker squeaks, the note slap, the microwave and the music bed |
| [render_standup_v4.py](render_standup_v4.py) | The render: frames to video with mastered audio |

It was made in a larger studio setup and imports a few helpers that aren't in this repository, so read it to see how
each beat is built rather than running it as is. To make your own short, start from
[engine/stories/_template.py](../../../engine/stories/_template.py) and render it with `python -m stickman render`.
