# What-if stories: rules for every AI or person who builds one

For every long widescreen cartoon story. Two are finished: `stories/space-100-years/` (13 chapters) and `stories/jump-anywhere/` (12 chapters). Read this before writing or building a chapter, so every
new story looks, sounds and flows the same as those. Explainer Shorts have their own guide: `docs/explainer-shorts.md`.

**Work on one chapter at a time.** Finish it, show it, stop, and wait for the user's yes before the next one, unless the user asked for the whole film in one go.
**Start every chapter with `stories/new_chapter.py`** (it copies a finished chapter that uses the shared toolkit `stories/kit/`). Never edit a finished chapter: `stories/` is ignored by git, so a change cannot be undone.

## The story

- Second person, present tense: "You put your hands up." It really happens. Never a dream, a simulation or a lesson.
- Open on the climax and cut away just before it lands. Then go back and earn it.
- One person to care about (in the model: Mira). One person who wronged you (Crane). Every chapter turns something: *but*, *so*, never *and then*.
- Real facts are the rules of the world (bone loss, orbit, water). Only the one "what if" is invented. List what is real at the end of `story.md`, with sources.
- Small details come back later (in the model: three flashes, the empty seat, the hatch that records). Before building a chapter, read all of its `story.md` and keep every detail.
- Short sentences, spoken words. 60-80 words for 30 seconds. Each sentence must be something you can *show*.
- End a chapter on a picture or a line that makes the next one necessary.
- Study other channels for pace and feeling only. Never copy their plots, characters, names or lines.

### The flow of a whole story: 10-13 chapters, 8-10 minutes

| Part | Job | In the model |
|---|---|---|
| 1 | The climax, cut off just before it lands. Two facts that do not fit together make people stay | walking towards sixty tonnes of falling steel, 122 years old |
| 2 | Back to the start: the "what if", and a small promise to the person you love | the injection; three flashes every night |
| 3 | The betrayal, and a small detail that will matter later | the last seat; the hatch records |
| 4-5 | The real problem, a real fact, and your plan with one simple rule | bones waste away; one more g every year |
| 6-7 | Progress with a price, and first contact | year nine, one flash back |
| 8 | The lowest point: you nearly stop | the light goes out for nineteen days |
| 9-11 | The one who wronged you causes the disaster from part 1; you use everything you learned | the falling hub, the catch |
| 12 | Justice without violence, using the detail from part 3 | the recording |
| 13 | A quiet, small ending with the promise from part 2 | "You're late." "You left the light on." |

Use this shape, never this plot. Write a new cast, new places, new details and new last lines. `story.md` is written like the model: chapter title with its time, spoken lines after `>`, stage directions in *italics*, and "What's real" with sources at the end.

## The cast

- **A new story gets new people.** Put a cast table into its `story.md`: name, age, look, colours, role. Then write each as one `CharacterSpec` line in the first chapter that shows them, and copy that line into later chapters. Never retype colours from memory.
- Same body, same face, same outlines for everybody. Make people different by hair, hat, clothes colour and one object they carry.
- 2 people who matter, 2-4 helpers. A viewer must know each one from a small picture.

The cast of `space-100-years`, only for that story:

| Who | Look | Where it is written |
|---|---|---|
| You, the hero | swept dark brown hair, white suit with orange-red trim; at home an orange hoodie | `hero` in `scene.py`, `home` in `ch02/scene.py` |
| Mira, your sister, 8 | brown hair with two bunches and a fringe, yellow dress, red boots, red and orange torch | `mira` in `ch02/scene.py` |
| Crane, who pays for it all | blond, gold trim, a smug half smile. Never ages | `crane` |
| Yara, Tomas | crew: dark hair in a knot, teal trim / white knit cap, gold trim | `yara`, `tomas` |

## The look

- Widescreen 16:9, 30 pictures a second, cartoon engine, `LOOK` from scene 1.
- **Every important object is as crisp as the people:** dark ink outline (`put(...)`), panel lines, two or three flat tones with a hard edge, and in focus. The user rejected a ship without these as "too soft".
- 6-10 shots in 30 seconds. Each shot has one clear thing to look at, a slow camera move, and a reason to exist in the spoken line.
- Change size between shots: wide, close, very wide. Use one big camera move in a chapter, at the emotional turn.
- Faces carry the story. Change an expression behind a blink. Leave people's mouths away from the words at the bottom.
- Each place has its own light: orange dawn, clean white lab, blue night with warm lamps, black orbit with a blue edge.

## The sound

- Narrator: always the engine's own Kokoro voice, `n` in `kit/sound.py`, made on this PC. It is the voice of every story. A child: `child` in the same place. Every other speaker gets a clearly different voice.
- Speak each line in one go and open the pauses with `|.5`. Cutting a line in the middle eats word ends.
- The voice is finished first. Every cut, flash and mouth movement comes from `timing.json`, so the picture follows the voice. Never stretch the voice to fit a picture.
- A quiet sound bed for each place, one clear sound for each event, and silence where it hurts. Give the promise of the story its own tiny tune and bring it back (in the model: three flashes, three notes).

## The toolkit: `stories/kit/`

Everything a story needs is already there. A chapter is only two files, `sound.py` and `scene.py`. **Never copy or rebuild what the kit has, and never change the kit for one film.**

| File | What it gives |
|---|---|
| `kit/sound.py` | voices, word times, pauses and all sounds: `{mark}` before a word saves its time, `\|.5` is a pause, `wait=` is a pause before a line |
| `kit/light.py` | `light(m, "evening")`: station, day, morning, sunset, evening, night, storm, space and more, up to four lamps |
| `kit/colour.py` | `C("#hex", style)`: matte, glow, shiny, brick, house, paving, panel, ground, planks, screen, cloth ... At most 240 colours in one chapter |
| `kit/people.py` | `person(...)`: every person, with hair, clothes, faces, talking, sitting, falling, crying |
| `kit/props.py`, `kit/things.py` | words, numbers, television, sparkles, ink outlines (`put`), camera (`Shots`), the finished picture (`frame`) |
| `kit/close.py` | a big hand and a big sneaker for close pictures |
| `kit/film.py`, `finish.sh`, `whole.py` | test pictures, movement check, final render, joining the film |

Each story has its own `voices.py` (who speaks how), `sets.py` (its people, places and objects) and `check_film.py`. Read `stories/jump-anywhere/sets.py` and `ch11/scene.py` as the example.

## The steps

Run everything from `E:\animation-engine`. `PY` is `.venv\Scripts\python.exe`. `STORY` is the story's folder name, such as `jump-anywhere`.

1. **Story:** write `stories/STORY/story.md`. **Show it to the user and wait for a yes.** (Already there? Read all of it.)
2. **Shot list** for this chapter: spoken line, picture, camera, light, sound. **Show it and wait for a yes.**
3. **Set up:** `PY stories/new_chapter.py STORY ch01 the-short-name`. The copy still tells an old chapter: rewrite it. For a new story also put new people and places into `sets.py` and new voices into `voices.py`. From chapter 2 on, start from your own last chapter with `--from STORY/ch01`.
4. **Voice, sound and timing:** put the lines, cuts and sounds into `ch01/sound.py`, run `PY stories/kit/film.py sound STORY/ch01`. It writes `voice.mp3`, `words.json` and `timing.json`.
5. **Build the shots** in `ch01/scene.py`: one function for each shot, one `S.add(...)` for each camera. Things used by more than one chapter go into `sets.py`.
6. **Test pictures, never a draft film:** `PY stories/kit/film.py look STORY/ch01 1080 3.6 8.2 15`. They are saved in `E:\animation-engine-output\STORY\look\`. Look at two or three moments of every shot, and fix.
7. **Movement:** `PY stories/kit/film.py move STORY/ch01`. No line may say `LOOK`.
8. **Final film and all checks:** `bash stories/kit/finish.sh STORY ch01` (6 to 8 minutes for 50 seconds of film). It must end with `ALL CHECKS PASSED`. Then really open the two pictures in `E:\animation-engine-output\STORY\ch01-check\` and look at them.
9. **Show the user** the film, say what was not checked (an AI cannot hear the sound), and stop.
10. **When every chapter is finished:** `PY stories/kit/whole.py STORY the-film-name`. It joins the chapters without losing quality, writes the chapter times for YouTube, and checks the whole film. Open the two pictures in `whole-check\` and look at them.

### Rules that keep the checks green

- `cast=` in `frame(...)` lists people whose face can be measured: cheek towards the camera, upright, not behind the words at the bottom. The first one must be visible in the first shot.
- In at least one shot of every chapter someone stands still with both feet visible (leave `planted` as it is). People who walk, turn, sit or fall get `planted=False`.
- `world(m)` is built once for the whole chapter: draw every place the chapter uses there. Things that move are drawn in the shot's own function.
- Someone who is tilted with `R=` turns round a point 1.75 above the feet, not round the feet.
- The camera sees up to 900 units (450 metres).

## Faults that already happened

| What was seen | Why | What to do |
|---|---|---|
| Ship looked soft | no outline, out of focus, washed out by haze | see "The look" |
| Brown hair turned ginger under lamps | the engine *adds* orange light (`flash`) to dark colours | darker, bluer hair colour in lamp-lit places (`#180c28`) and `flash` at .27 or lower |
| Smile vanished during a blink | the own mouth was drawn only for "neutral" | draw `mouth()` for "neutral" and "blink" |
| Two faces blended in one picture | expression changed in the middle of a picture | use `snap()` for the time of every change |
| Torch beam started in the wrong place | some surfaces did not add `beam()` | every surface behind the beam adds it |
| Camera check failed far from the centre | rounding noise at large coordinates | build the path round zero and move it with `there()` |
| Whole scene trembled | grain that differs from picture to picture | look at neighbouring pictures, keep `check_film.py` unchanged |
| Render stopped at the end | ffmpeg does not accept `.45` | write `0.45`; `film.py join` finishes without drawing again |
| Big dust looked like balloons | single balls | `lumpy=True` in `puffs()` and `smoke()`, or `dustbank()` (in `jump-anywhere/sets.py`) |
| Faces at night were grey | shot light "moon" | `light="evening"` for the shot, and night only for the sky |
| Feet came through a tilted floor | turned round the wrong point | see the rule about `R=` above |
| A worried person seemed to laugh | face "squint" | use "surprised", "determined" or "sad" |
| A tower or a yard was missing | `world()` asked for the shot's name | always draw every place in `world()` |
| "The city feels empty" | four people, no cars, bare sky behind him | a crowd, traffic, tall houses to the horizon and something in the air in every city shot; ready pieces in `double-every-hour/city.py` (`busy`, `rush`, `watchers`, `queue`, `heli`) |
| Thumbs up looked wrong | a big hand was stuck on the rig's round hand, without a sleeve | one real hand joined to the shoulder by an arm and a cuff, in the colour of the face: `thumb()` and `hand_on()` in `double-every-hour/city.py` |
| A giant far away looked white | the engine adds haze to a far body when the camera is sharp on something near | draw him smaller and nearer with `nearer()` in `double-every-hour/city.py`; on screen he keeps the same size |
| Two numbers lay over each other | the number changed in the middle of a picture | compare the time with `snap()` |
| The ground blinked dark for one picture, though every check passed | flat layers only 4 cm apart swap when the camera is far away | keep ground layers about 1 unit apart in far shots; run `double-every-hour/blink.py <film> <chapter>` on the finished film and look at every shot with more than 2% |
| His face was hidden | a cup, a tool, a crowd or a caption lay between camera and face | look at one picture of every shot: nothing on the line from camera to face, heroes nearer to the camera than the crowd, nothing important in the lowest 28 % of the middle |
| He looked angry while he should look calm | the face "neutral" with a smile below .3 | `smile=.35` or more, or the face "sad" |
| Gold and yellow things looked olive | `shiny` paint in cartoon light | matte, or `C(colour, "glow", .92)` |
| Shots were missing in the movement check | a shot crashed just before its cut (a power of a negative time) and took its neighbours with it | clamp the time first, `u = F1(u)`; the check must say "n of n shots checked" |
| Two suns in the evening | the evening sky already has a painted sun | do not draw another one |
| Dust looked like big potatoes or balls | puffs too large for the place | puff size about a tenth of the person, far from the face |
| A big pointing finger looked odd | seen from below, without its nail | point it down from above, whole hand in the picture, nail towards the camera: `digit()` in `fourteen-what-ifs/ch08/scene.py` |
| A shot opened on one flat colour (green, blue, red) for a third of a second | the camera starts or passes inside a tree, a wall or a person; one picture from the middle of the shot does not show it | before the final render look at the FIRST and the LAST picture of every shot: `fourteen-what-ifs/edges.py chNN` gives the times, `edges.py chNN sheet` makes the sheet |
| The scoreboard blinked yellow | frame and screen only 30 cm apart, seen from 70 units away | at least 1 unit between flat things in far shots, not only on the ground |
| The paving of a big square, a stadium roof or a dance floor blinked in patches, though every check passed | two layers closer than 1 unit, or an ink outline round a building shell seen from more than 60 units | ground 1 unit under the paving, outline 0 for far shells, both tile colours at one height; run `fourteen-what-ifs/steady.py chNN` BEFORE the render (three neighbouring pictures of every shot) and `flicker.py <film> chNN` after it |
| A raindrop looked like a pole | it fell right in front of the camera | rain and snow stay at least 3 units away from the camera |
| A counter showed two numbers on top of each other, or a mouth looked doubled for one picture | the value changed inside one picture, and motion blur mixes several moments of it | anything that JUMPS (counters, clocks, poses picked with `int(..t)` or `sin(..t) > 0`) uses the picture's own time `frame_no(t) / 30`; smooth movement keeps `t` |
| A long red spike hung from a monkey's face | the mouth of `_monkey`, `_frog` and `dressed()` is a size, not a step: 1 is wide open, 5 or 6 is a spike | 0 or 1 only; `animal(mouth=6)` is something else and is fine |
| The windows of a bus flashed grey and black, though ALL CHECKS PASSED | panes only 2 cm in front of their frames, wheels level with the side | at least .1 between every flat part of a vehicle; never skip the `blinks:` lines after a render: `long-tools/spots.py <story> <out.jpg> 07:18.53` marks the place and shows three neighbouring pictures (rain, tears, shaking are fine, a surface that changes colour is not) |
| `town()` drew a model town, or complained about `near` | two older films both have a part called `town` and the later import wins | say which one: `afraid.town(...)` for the people in the street |
| A queue in the street could not be read | a parked car stood between camera and animals, and from the side of the houses everything is seen dark and from behind | camera above the first one in the queue, looking along it, rising |

Ready pieces for new stories: `stories/fourteen-what-ifs/more.py` (`from more import *`): crowds, a big city square, kitchen, statues, diamonds, swimming, a real giant next to a person (`person` with `size=34`). `one.sh chNN` there renders, checks and makes the phone copy of one film.

## Never

- Upload, publish or schedule without the user's yes. Print or commit `.env`.
- Change files in `engine/`: other films use them. Put what a chapter needs into its own folder.
- Raise a limit, remove a check, or say "finished" when something was not checked.
- Run two renders at the same time, or work on a chapter another AI is building.
