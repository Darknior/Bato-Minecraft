# Translate Bato Minecraft

Each UTF-8 JSON file in this directory represents one language. The launcher discovers files when it starts. To contribute, edit the relevant file or copy [en.json](en.json) and name the copy after the language code, for example `nl.json` or `pt_BR.json`. Use lowercase ISO language codes and uppercase region codes. A region can override only the strings that differ from the main language.

1. Set `name` to the language name as its speakers write it, such as Nederlands.
2. Translate the **values** under `messages`. The French keys are identifiers shared by all files. Keep them unchanged, including spaces, punctuation and capitalization. Keep the leading and trailing spaces of fragments used with numbers or file names. Keep product names and URLs intact.
3. Put the file in `langues/` beside `menu.py` and restart the launcher. Choose **Language** to review the main menu, installation, profiles, conflicts and update dialogs. Check that long labels fit. For a regional test, select **Auto** with the corresponding EmulationStation locale.
4. Run `python3 -B -m unittest test_language` from the project root and open a pull request with your JSON file. Mention the locale tested and include a screenshot if possible.

For example, `pt_BR.UTF-8` selects `pt_BR.json`, then `pt.json`, then English. Blank or missing messages fall back individually. Invalid JSON files are ignored. New scripts may require suitable system fonts.

Release builds carry the catalogues inside the launcher for compatibility with the existing updater. The launcher writes individual files on first start. Later releases replace unmodified copies and preserve local edits. Do not commit the generated `.installed` file.
