# Git Diff Viewer

Apple-style dark-mode Git Branch Diff Viewer with VS Code Dark+ syntax highlighting.

## Run Locally
```bash
python3 server.py
# Open http://localhost:8765
```
Optional local Basic Auth:
```bash
AUTH_USERNAME=me AUTH_PASSWORD=secret python3 server.py
```

## Deploy to Render
1. Push this folder to a GitHub repo.
2. Create a **New Web Service** on Render (or use `render.yaml`).
3. **Start Command**: `python3 server.py`
4. Set **Environment Variables** in Render:
   - `AUTH_USERNAME`: your private login username
   - `AUTH_PASSWORD`: your private login password
   - `GITHUB_TOKEN` *(optional)*: Personal Access Token if cloning private GitHub repos from the UI.
