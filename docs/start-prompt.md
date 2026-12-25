# Prompt for Gemini (or any AI): make a long "what if" video

Open the folder `E:\animation-engine` in Antigravity, start a new chat, paste everything in the box, and change only the first line.

```text
MY IDEA: What if you could breathe under water?

Make a long "What if" cartoon video from this idea, in the folder E:\animation-engine. It must have the same drawing style, narrator voice, story flow and quality as the ones already made there. Do not invent your own style or tools.

READ FIRST, completely:
1. AGENTS.md
2. docs/what-if-stories.md  (the rules, the steps and the commands)
3. stories/space-100-years/story.md and stories/jump-anywhere/story-final.md  (two finished stories)
4. stories/jump-anywhere/voices.py, sets.py, ch11/sound.py and ch11/scene.py  (the example of a finished chapter)
5. the notes at the top of every file in stories/kit/  (the shared tools: use them, do not write your own)
The stories folder is ignored by git. If a search does not show it, open it directly.

THEN WORK IN THIS ORDER:
1. Tell me in 5 short lines what you learned: story flow, look, voice, checks, what you must not touch.
2. Write the full story: 10 to 13 chapters, 8 to 10 minutes, new characters and a new plot, with the real facts and their sources. Show it to me. STOP and wait for my yes.
3. For chapter 1, show me a table: spoken line, picture, camera, light, sound. STOP and wait for my yes.
4. Set the chapter up with stories/new_chapter.py. Then make the voice, the sound, the pictures.
5. Make test pictures, open them and look at them. Fix what is wrong. No draft film.
6. Make the final with stories/kit/finish.sh. It also runs every check. Open the pictures it saves and look at them.
7. Give me the file path, the check result and an honest list of what you did not check. STOP and wait for me before the next chapter.

RULES:
- Simple English and short messages.
- One chapter at a time. One render at a time.
- Never change a finished chapter, the engine folder, stories/kit, or a check to make it pass.
- Never copy plots, characters or lines from other channels.
- Never upload, publish or schedule. Never open, print or commit the .env file.
- If something fails twice, stop and show me the error. Do not guess.
```

To go on with a story that is already started, use this first line instead and leave out step 2:

`CONTINUE: stories/YOUR-STORY, build chapter 3 "ITS NAME".`
