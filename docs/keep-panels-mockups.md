# Black Keep panels: the lettering that was not picked

2026-12-25. Unit info, the bag and equipping were drawn first
(`tools/blender-sprites/keep/panels.js`) and approved except for the big doubled
letters of the unit's name and "Bag". Three quieter styles were shown:

1. **Bold capitals**, the heading face, one colour.
2. **Plain letters**, the same as the names on the Collection cards. **Picked and built.**
3. **Carved capitals**, cut larger and shaded in the unit's quality metal.

To see the others again, set `window.LETTERS` to 1 or 3 in `panels.js`. Later
panels keep to style 2: no doubled-up letters for headings.

# Open books: the rooms that were turned down

2026-12-25. Four settings for an open Compendium book were drawn (`tome.py`,
`books.js`): one great page on a lectern, two narrow pages in the Archivist's
hands, a chained black codex, and his hands holding one page. The user wanted none
of them: the book should pop up as before, only with a better animation from the
cover to the first page. That is what was built, with no room around it.
