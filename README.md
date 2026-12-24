# Git Diff Viewer

A lightweight, zero-dependency **Git Branch Diff Viewer** styled in **Apple macOS Dark Mode** with **VS Code Dark+** syntax highlighting. Built with a pure Python standard-library backend (`server.py`) and a single-page HTML/CSS/JS frontend (`index.html`).

## What This Project Does

Instead of wrestling with cluttered terminal diffs or heavy desktop tools, Git Diff Viewer gives you a clean, 3-step browser interface to inspect changes between any two Git branches (or your uncommitted working tree):

1. **Step 1 — Choose Repository (`#repo`)**: Open any local Git folder (via path or native folder picker) or paste an `https://` Git repository URL to clone/fetch automatically.
2. **Step 2 — Select Branches (`#branches`)**: Pick a **Left (Base)** branch and a **Right (Compare)** branch (or **Working Tree** for uncommitted local changes).
3. **Step 3 — Diff Workspace (`#diff`)**: Browse all changed files with a side-by-side or unified diff viewer.

## Features

- **Apple macOS Dark UI** with URL hash routing (refreshing or using browser Back/Forward keeps your current page, branches, and open file).
- **VS Code Dark+ Syntax Highlighting** for Python, JavaScript/TypeScript/JSX/TSX, HTML, CSS, JSON, SQL, Shell, YAML, and Markdown.
- **Side-by-Side & Unified Views** with word-level inline change highlights and line-by-line wrapping.
- **Sidebar Navigation**:
  - Toggle between **Flat** list and collapsible **Folder Tree** (`Flat | Tree`).
  - Filter by status (**All**, **Mod**, **Add**, **Del**, **Ren**) or search by filename/folder.
  - **Files | Commits** tabs to inspect individual commits between two branches.
  - **Reviewed checkboxes** with a live progress bar (persisted in `localStorage`).
- **In-File Search** (`Find in file…`) and **Export `.md`** summary report.
- **Keyboard Shortcuts**:
  - `/` — Focus file search
  - `J` / `K` — Next / Previous file
  - `N` / `P` — Jump to Next / Previous diff hunk
  - `V` — Toggle Side-by-Side / Unified view
- **Private Deployment Ready**: Built-in **HTTP Basic Auth** (`AUTH_USERNAME` & `AUTH_PASSWORD`) and Render configuration (`render.yaml`).

## Project Structure

- `server.py` — Zero-dependency Python HTTP server & Git API (`/api/browse`, `/api/clone`, `/api/branches`, `/api/commits`, `/api/diff-summary`, `/api/file-diff`, `/api/health`).
- `index.html` — Complete frontend UI (3-page router, sidebar, side-by-side/unified renderer, VS Code Dark+ tokenizer).
- `render.yaml` — Render Web Service blueprint.
- `README.md` — Project documentation.

## Run Locally

Requires Python 3.9+ and `git` installed.

```bash
python3 server.py
```

Open **`http://localhost:8765`** in your browser.

To test with HTTP Basic Auth locally:

```bash
AUTH_USERNAME=admin AUTH_PASSWORD=yourpassword python3 server.py
```

## Deploy on Render

1. Push this repository to GitHub.
2. On [Render](https://render.com), create a **New Web Service** from the repo (it will detect `render.yaml`, or set Start Command to `python3 server.py`).
3. Add the following **Environment Variables** in Render:
   - `AUTH_USERNAME` — Your private username for the browser login prompt.
   - `AUTH_PASSWORD` — Your private password for the browser login prompt.
   - `GITHUB_TOKEN` *(optional)* — A GitHub Personal Access Token (Read-only Contents) if you want to clone private GitHub repositories from the Step 1 UI.
