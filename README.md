# Palworld Pal Editor 0.3
By Chris Jewell  
Navy Veteran

An external Windows save editor for local Steam Palworld saves. Nothing is installed into the game.

## Install and launch

1. Install [64-bit Python 3.12](https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe). Leave **Tcl/Tk and IDLE** and **Python Launcher** enabled. A different Python version by itself is not enough.
2. Open Command Prompt and run `py -3.12 -m pip install Pillow`.
3. Download [Palworld-Save-Editor_Windows_1.1.9_d218fd0.exe](https://github.com/xyuqikzz/Palworld-Save-Editor/releases/download/1.1.9/Palworld-Save-Editor_Windows_1.1.9_d218fd0.exe). Leave it in Downloads or select it when prompted. Do not install or run that editor. Pal Editor checks the exact file and uses the save reader and reference data from it locally.
4. Right-click this ZIP and choose **Extract All**. Keep all extracted files together in a folder you can write to. Close Palworld, then double-click **Open Palworld Pal Editor.cmd**. Do not run it from inside the ZIP.
5. Choose the island and character. Check the displayed name, level and Pal count, then click **Back Up Save** before editing. Close the editor before starting Palworld again.

## Edit, add, and find Pals

- Select a Pal to see its portrait, level, stars, stats, passive effects and active skills. Use **Preview & Save Changes** for edits. You can equip moves the Pal already knows.
- **Set 4 Stars** sets the native full-condensation rank and clears unfinished progress toward the next star. It keeps level, talents, souls and skills. For an eligible level-one Pal whose current HP exactly matches its verified maximum, it saves the new full HP. In other cases current HP is retained and the game calculates the remaining rank bonuses.
- **Add Pal** defaults to species you do not own and adds a supported level-one Pal to a free regular Palbox slot. Local Steam solo host only. If the world is empty, you need a native Pal in another local island to use as a read-only template, or catch one first. No existing Pal is removed. Unsupported bosses, NPCs and other variants are excluded.
- **Open Paldeck** searches the reference catalog. **Location** opens the Palpagos coordinate map with Day/Night filters. Select a point to see its in-game X/Y and use **Copy X/Y**. The markers are documented habitat samples, not precise guaranteed encounters. Some species and other maps have no verified points.
- **Restore Backup** requires the specific island backup folder containing Pal Editor Backup.json. It validates the backup and backs up current island data before restoring.

## Compatibility and testing
Windows Steam local saves only. Xbox/Game Pass and dedicated-server saves are not supported. The Windows launcher and copied-save edit, add, upgrade and restore paths were tested. Added Pals and altered saves have not been verified in a native gameplay session. Keep the original backup.

## Credits
Thanks to [xyuqikzz](https://github.com/xyuqikzz/Palworld-Save-Editor) and [KrisCris](https://github.com/KrisCris/Palworld-Pal-Editor) for the independently downloaded save-editor components and reference data used locally. Habitat and coordinate references are based on [PalDB](https://paldb.cc/) and [beliarance/palworld-kb](https://github.com/beliarance/palworld-kb), including names, documented coordinates and availability. Region labels are approximate. No game map art, portraits, save files, or dependency binaries are bundled. Palworld belongs to Pocketpair. AI assisted with development. This tool is unofficial.
