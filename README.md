<img src="dummies/web/logo.png" width="160" align="right" alt="Group logo">

# DCS Settings for Dummies

A small Windows tool that sets up graphics and controls for DCS World, and explains what everything means.

![The graphics page](docs/graphics.jpg)

> **Early version.** The tests use pretend aircraft. It has not been tried on a PC with DCS yet. It backs up every file before changing it. If something is off, please open an issue.

## What it does

**Graphics**
- Explains each setting in plain words, with its likely cost for your graphics card, processor and video memory.
- Shows pictures of the difference. Drag the slider to compare. You can put your own DCS screenshots there too.
- Fits its advice to what you look at: a screen, a screen with head tracking (TrackIR, opentrack), or VR.
- Works out the cost of each setting from your resolution and refresh rate, or from your headset. It knows 24 headsets, and you can type in another.
- Spots wasteful combinations, such as DLSS together with MSAA.
- Explains DLSS, DLAA, FSR, MSAA, SSAO, TDC and many more words.

![Choosing a screen, head tracking or VR](docs/view.jpg)

![Comparing two settings](docs/compare.jpg)

**Controls**
- On first start it asks if you have a collective, a throttle, or both. You can change that later under Setup.
- You show it once which lever does what. It then sets those axes in every aircraft.
- With both levers, you choose collective, throttle or both for each aircraft.
- It removes the double axis bindings that DCS makes when you have several joysticks.
- A new aircraft can be set up by itself the next time you start the tool.
- **All official aircraft are supported**, each seat with its own button advice. The only mod it supports is the free [Community A-4E-C](https://github.com/Community-A-4E/community-a4e-c). Other mods are left alone.
- It advises which buttons to set per aircraft. Press the button on your joystick to set it.

![Choosing collective, throttle or both per aircraft](docs/controls.jpg)

## Start

1. Download `DCS-Settings-for-Dummies.exe` from [Releases](../../releases).
2. Close DCS.
3. Run it and choose **Yes** to install. You get a shortcut on the desktop and in the Start menu. No administrator rights needed. Choose **No** to run it once without installing.
4. A page opens in your browser. It runs only on your own PC.

**Updates:** each time it starts, the exe looks on GitHub for a new version, checks the download and puts it in place. Nothing about you or your PC is sent along. You can switch this off under Setup.

**Remove it:** Windows Settings, Apps, DCS Settings for Dummies. Your settings and backups stay.

Windows may warn you, because the file is not signed. If you would rather not run the exe, install [Python](https://www.python.org/downloads/) 3.10 or newer, download the code and double-click `Start.bat`. Nothing else needs installing.

**No DCS on this PC?** Double-click `Try the demo.bat` to look around with pretend aircraft.

## Check this the first time

1. Start with **one** aircraft.
2. In DCS, open Options, Controls, and choose that aircraft and Axis Commands.
3. Move each lever. If one works backwards, tick *Reversed* in the tool and set the axes again.
4. Happy? Then set all aircraft.

Not right? Open **Backups** and go back.

## What it touches

| What | Where |
|---|---|
| Graphics | `Saved Games\DCS\Config\options.lua` |
| Controls | `Saved Games\DCS\Config\Input\<aircraft>\joystick\*.diff.lua` |
| The tool itself | `%LOCALAPPDATA%\Programs\DCS Settings for Dummies` |
| Your choices and backups | `Saved Games\DCS Settings for Dummies` |

It never changes the DCS program folder, and it refuses to save while DCS is running.

## Good to know

- The example pictures are our own drawings of each effect. They are not DCS screenshots.
- Costs are a rough model: pixels times frames per second, held against an estimate of your graphics card. Your own frame counter is the judge.
- Headset numbers come from makers and reviews. If yours is wrong, choose "Another headset" and please open an issue. They live in `dummies/view.py`.
- Button advice comes from general practice. Only commands that your aircraft really has are shown.
- Some aircraft name their axes in an unusual way. The tool then tells you to check, or leaves the axis alone.

## For developers

Only Python's standard library is used.

```
python -m unittest                    run the tests
python tools/make_catalog.py          rebuild settings and glossary
python tools/render_examples.py       redraw the example pictures
```

`dummies/lua.py` is a small, closed-off Lua interpreter. It reads each aircraft's own control files, so new official aircraft work without an update of this tool: DCS's own list of installed modules (`autoupdate.cfg`) shows which ones are official. `dummies/aircraft.py` holds the list of names.

To release: raise `VERSION` in `dummies/app.py`, commit, and push a tag such as `v0.3.0`. GitHub tests, builds and publishes it, and everyone's copy updates itself.

## Thanks

The command numbers in `dummies/data/icommands.json` come from the LuaToolsPlugin project of [DCS-OpenSource](https://github.com/DCS-OpenSource).

DCS World is a trademark of Eagle Dynamics. This is a fan project, with no link to Eagle Dynamics. Free to use, but not to change: see [LICENSE](LICENSE). Parts made by others keep their own licences.
