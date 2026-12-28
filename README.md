# tanzimredwan.com

Personal website of Tanzim Redwan: a plain static site that Hostinger can serve straight from this
repository.

## What's where

| Path | What it holds |
|---|---|
| `index.html` | The whole site: design, layout and the code that shows the content |
| `content.json` | About text, press page, search details, footer links, the list of notes, and quotes |
| `style.css` | The design, shared by both pages. Run `python3 build.py` after changing it, so past visitors get the new version |
| `build.py` | Copies the text from `content.json` into the pages so search engines can read it |
| `press/index.html`, `robots.txt`, `sitemap.xml` | Made by `build.py`; do not edit by hand |
| `notes/*.md` | One file per note, written in simple Markdown |
| `images/` | Pictures used in notes; `images/art/` holds the comic panels and the book drawings |

## Editing (all of it can be done on github.com, no code)

**After changing About, press, search details or footer links:** run `python3 build.py` in this folder and commit what it
changes. Visitors see About edits without it, but the press page and what search engines read only update when it runs.

**Press page:** edit `"press"` in `content.json`. Leave `"date"` empty if you do not know it.
For an article in Bengali, write the English headline in `"title"`, the Bengali one in `"original"`, and add `"lang": "bn"`;
the page then shows (BN) after the headline.

**About page:** edit `"about"` in `content.json`. Keep line breaks as `\n`; a blank line between paragraphs is `\n\n`.

**Pictures on the About page:** the files live in `images/art/` and are placed by lines in `"about"` that start with `[[`:
`[[kind | images/art/file.webp 1200x666 | description | caption]]`. The two numbers are the file's width and height in pixels;
the picture shows at half that size. The caption is optional. The kinds are `hero` (opening panel, each line of text under it
becomes a caption box), `beside` (text on the left, framed picture on the right), `side` (the same without a frame), `wide`
(heading above a full-width picture), and `pair` or `four` (rows of pictures: repeat `file | description` for each one). `[[why]]` has no picture: white text on a black panel.
Text for a section goes on the lines straight under its `[[ ]]` line: `## ` for the heading, `- ` for list items.
Save new drawings as lossless WebP. Browsers keep pictures for 30 days (`.htaccess`), so give a changed picture a new file name.
A `- ` list on its own, with blank lines around it, becomes a row of boxes (the three Project Q2 programs); start each with a `**name**`.

**Search and AI answers:** `build.py` writes the page title, description, share image (`"seo"."image"`, 1200x630), structured data
(person, organization, book, papers) and the sitemap. Run it before publishing so those match the page.

**The book on the press page:** edit `"book"` inside `"press"` in `content.json` (text, publisher logo, photo, cover, three panels, credit),
then run `build.py`. The drawings are from the novel, so keep the credit line with them.

**Footer links:** edit `"links"` in `content.json`. A link with an empty `"url"` is hidden (Google Scholar is waiting for
its link).

**Add a note:**
1. Create `notes/your-note-name.md` and write the note.
2. Add an entry to `"notes"` in `content.json`:
   ```json
   { "id": "your-note-name", "title": "Your Note Title", "date": "2026-12-01", "file": "notes/your-note-name.md" }
   ```
3. Put any pictures in `images/`.

**Writing a note (Markdown):**
- Leave a blank line between paragraphs.
- `## Heading`
- `**bold**`, `*italic*`
- `[link text](https://...)`
- `> quote`
- `- list item`
- `![caption](../images/picture.png)` on its own line: shows a picture with a caption. The path is relative to
  the note file, so it also displays when you open the note on GitHub.

**Quotes:** edit `"quotes"` in `content.json`. They show in the order listed.

## Previewing on your computer

The page loads its content files, so open it through a small local server rather than double-clicking `index.html`:

```
python3 -m http.server 8000
```

Then visit http://localhost:8000.

## Publishing

1. **Put this folder on GitHub.** In GitHub Desktop: File → Add Local Repository → choose this folder → Publish
   repository. Alternatively, create an empty repository on github.com and upload the files.
2. **Connect Hostinger.** In hPanel, open the website for tanzimredwan.com → Advanced → Git.
   - Enter the repository's address (for example `https://github.com/tanzuo017/tanzimredwan.com.git`) and the branch
     `main`.
   - Leave the install directory empty so it deploys into `public_html`, which must be empty first.
   - Click Deploy.
   - A public repository needs nothing else. A private one needs the SSH key Hostinger shows to be added to the
     repository as a deploy key.
3. **Automatic updates.** Hostinger's Git page offers an auto-deployment webhook URL. Add it in the GitHub repository
   under Settings → Webhooks, and every change pushed to GitHub goes live.
4. **HTTPS.** In hPanel, make sure SSL is enabled for the domain.
