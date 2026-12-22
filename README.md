# AI Banner and Emailer Generator

A small web app that turns a size and a short description into a finished HTML/CSS banner or an HTML email. An AI model writes the markup, and plain code checks it before you see it.

![Screenshot](docs/screenshot.png)

## What it does
- Every result follows one structure: 1 or 2 images, a main heading, a subheading, then a call-to-action button. Banners that are very wide put the image on the left and the button on the right; other sizes stack everything. Emails put the images on top. You can upload up to 2 pictures from your computer or paste image links. Uploads are resized in the browser, and the AI model never sees the image data: it only writes placeholder names (IMAGE_URL_1, IMAGE_URL_2) that the backend swaps for the real images afterwards. Without your own pictures, banners use simple drawn graphics and emails use placeholder images to swap.
- Type the requirement in plain words. The backend works out whether it's a banner or an email and reads the size from the text (for example "728x90"). Type, size, brand color and button label can also be set under "More options".
- The backend asks the Claude API for the HTML, then validates it.
- If a check fails, the exact errors go back to the model for a fix, up to 3 attempts.
- The preview is shown at real size in a sandboxed frame. You can copy or download the HTML.

## How it works
```
Browser form -> FastAPI /api/generate -> prompt builder -> LLM client
                                                    ^            |
                                      error list <- validator <--+  (retry up to 3 times)
```
- `app/intent.py`: reads the type and size from the user's own words, with sensible defaults.
- `app/prompts.py`: system and user prompts, plus the fix prompt that lists the failed checks.
- `app/validate.py`: deterministic checks. No scripts, iframes, forms or event handlers, no external resources, balanced tags, exact banner size, table layout and inline styles for email, alt text on images, text length limits.
- `app/generator.py`: the generate, validate and retry loop.
- `app/llm.py`: a live client for the Claude API and a demo client that works with no API key, so the app and tests run offline.
- `static/index.html`: the interface. The preview uses `<iframe sandbox>` so generated markup cannot run code.

## Run it
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-key   # optional: without it the app runs in demo mode
uvicorn app.main:app --reload
```
Open http://localhost:8000. With no API key it uses a fixed template. Set `ANTHROPIC_MODEL` to choose the model (see `.env.example`).

Docker: `docker build -t banner-gen . && docker run -p 8000:8000 -e ANTHROPIC_API_KEY=your-key banner-gen`

## Without a terminal
- **Windows launcher:** double-click `start.bat`. It sets up the environment the first time, starts the server and opens the browser. For live mode, put your API key alone on one line in a file named `key.txt` in the same folder (it is ignored by git).
- **Standalone page:** open `standalone.html` directly in a browser. It runs the same generate, check and retry logic in JavaScript. Without a key it uses the demo template. With a key typed into the page, it calls the Claude API straight from the browser. That is fine on your own computer, but never publish a page that contains a key. For a public demo, deploy the FastAPI version so the key stays on the server.

## Tests
```bash
pytest -q
```
13 tests cover the validators, the retry loop (a bad answer followed by a good one, and three bad answers), input validation, reading type and size from text, image placeholders and uploads, and the API.

## Design decisions
- **The model's output is untrusted.** Everything is checked in code before it reaches the user.
- **Retries use the real errors.** Telling the model exactly what failed works better than asking it to try again.
- **Rules live in code, not only in the prompt.** The prompt asks for the right format, and the validator enforces it.
- **No API key needed to try it.** The demo client keeps the project easy to run and test.

## Limits
- Email apps such as Gmail and Outlook block pictures embedded in the HTML. Uploaded images show in the preview, but for a real email they need to be hosted online, so the page can swap them for hosted-link placeholders when you copy or download.
- The validator checks structure and safety, not visual quality. It can't tell if a banner looks good.
- Email HTML is only checked for table layout and inline styles, not tested in real email clients.
- No authentication or rate limiting, so don't expose a deployment that has a live key.

## Next steps
- Test emails in real email clients, save a gallery of results, and add rate limiting.
