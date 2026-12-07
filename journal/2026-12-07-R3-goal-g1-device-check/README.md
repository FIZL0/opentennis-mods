# R3: goal G1 device check

**Verdict: nothing of goal G1 was found missing on what could be run (Linux fully; Windows for making the mod, not for playing it). It is not confirmed on the Mac, Steam Deck or a Windows PC with a real graphics card.** No "Goal G1:" task was filed: the two flaws filed below are cosmetic. The example, the easy export and the guide all work without them fixed.

Goal G1: "add an example mod that can be modified in blender. make it very easy for someone to make a mod. and have a simple guide."

![The mod made in this check, in the released game's --inspect view: Lola Starter with a repainted shirt and bigger head](my-hero.png)

*The mod made in this check, in the released game's --inspect view: Lola Starter with a repainted shirt and bigger head.*

Published: GitHub main equals local main (f0c320e). The check used GitHub's Download ZIP of main and the released OpenTennis v2.2.0.

## Checked

Linux (this desktop, Blender 5.3.0):

- Installed the committed hst_mod_addon.zip.
- Copied examples/starter_lola, repainted the shirt square, enlarged Head and Hair together, set id my_hero.
- Load donor's moves gave 48 Lola moves from the disc. Changed re_gu.
- File > Export gave a zip with mod.json, motions.glb and model/c00.glb, with only re_gu in motions.
- The guide's `--play --court 4` command showed the mod as 1P. The guide's `--inspect` command showed it too.
- Menus, driven with real key presses: Mods > Installed > Add mod, then the Reload popup. The character appeared on Character Selection under "My mods" with portrait and stats. Remove worked. All as the guide says.

Windows (Server 2025 VM, portable Blender 5.3.0):

- The same Blender steps gave the same result.
- The Windows-made mod folder renders correctly in the game on Linux.
- In the VM itself (Microsoft Basic Render Driver, software graphics), the `--inspect` picture came out torn apart, and a match quit with a GPU DeviceLost error. I put this down to the VM's software graphics; that is inferred, not confirmed.
- The VM is back as it was: scheduled task and files removed, VM stopped.

## Not verified

- Mac: ssh to the Mac timed out twice, so the guide's Mac commands are untried.
- Steam Deck: ssh timed out twice.
- Windows with a real graphics card: the VM has none, and no other Windows computer was used for the check.
- Whether the VM's torn picture also happens with the disc's own characters, so a real Windows fault in the game is not ruled out. Nothing was filed for it.
- The changed re_gu move was not watched playing in the game; it loaded without error.
- Blender's window was not clicked by hand. Operators ran in background mode; F5 did the on-screen check earlier.
- The Mods > Add mod file picker was a stand-in.
- Mods on iPhone, Android, web or handhelds.

## Filed

- D10: MAKE-A-MOD.md should say OpenTennis throughout, not Hot Shots Tennis Rust.
- B5: a Starter's bare thigh shows through the shorts in the idle pose. Fix the shorts and rebuild every Starter .blend.

Next: check the guide's Mac commands, and a Windows PC with a real graphics card, when one is reachable.

## Notes for the next session

- Released builds ignore HST_KEYS and HST_MENU, so drive menus under `gamescope --backend headless`. Press keys with `xdotool keydown/keyup` on gamescope's display, and take pictures with `gamescopectl screenshot`.
- For Add mod, set DBUS_SESSION_BUS_ADDRESS to a path that does not exist, and put a fake `zenity` on PATH that prints the zip path.
- Keep the player's saved files out of it: use a fresh game folder, with HOME and XDG_DATA_HOME in scratch and an empty `$XDG_DATA_HOME/hst` already made. A run with only HOME set copied the player's saved settings and store token file into the scratch game folder; the copies were deleted and the originals were untouched.
- `--shot-at` takes seconds (`--shot-at 600` timed out).
- On the VM, `ping -n ... >nul` did not wait; use PowerShell `Start-Sleep`.
