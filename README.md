# SIWESConnect

AI-powered SIWES placement platform for Nigerian university students.

## Tech Stack
- **Backend**: Python / Flask
- **Templating**: Jinja2
- **Styling**: Tailwind CSS (CDN) + custom `static/css/main.css`
- **JS**: Vanilla JS (`static/js/main.js`)

## Project Structure

```
siwesconnect/
├── app.py                  # Flask routes & data
├── requirements.txt
├── templates/
│   ├── base.html           # Shared layout (nav, footer)
│   ├── index.html          # Landing page
│   ├── login.html          # Login page
│   └── register.html       # Registration page
└── static/
    ├── css/
    │   └── main.css        # Animations, mesh bg, button styles
    └── js/
        └── main.js         # Nav scroll, mobile menu
```

## Setup & Run

```bash
# 1. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the dev server
python app.py
```

Visit **http://localhost:5000** in your browser.

## Moving to Production Tailwind (optional)

The project currently uses the Tailwind CDN for development.
For production, replace it with a compiled build:

```bash
npm install -D tailwindcss
npx tailwindcss init
# Set content paths in tailwind.config.js to ["./templates/**/*.html"]
npx tailwindcss -i ./static/css/input.css -o ./static/css/output.css --watch
```

Then swap the CDN `<script>` tag in `base.html` for:
```html
<link rel="stylesheet" href="{{ url_for('static', filename='css/output.css') }}"/>
```
