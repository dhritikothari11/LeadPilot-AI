# Submission checklist

Local verification: 16 tests passed; dashboard, API docs, leads, errors and outbox endpoints returned HTTP 200. Offline evaluation rerun on 36 events. Live evaluation remains pending; do not claim offline metrics as LLM results.

1. Copy `.env.example` to `.env`, enter your own API key locally, set `LEADPILOT_MODE=gemini`. Never commit the key.
2. Run `python -m eval.run --mode gemini`. Inspect fallback counts and failures; record actual results and explain prompt selection. Set token prices if known.
3. Run `python -m uvicorn leadpilot.api:app --reload`. Follow `docs/demo-script.md` and record your own narration. Booking and delivery are simulated.
4. Create an empty public GitHub repository named `leadpilot-ai`. From this folder run:

```bash
git init
git add .
git diff --cached --stat
git commit -m "Build lead automation workflow and evaluation harness"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/leadpilot-ai.git
git push -u origin main
```

5. Upload demo video as unlisted or otherwise accessible by link. Check both links in a private browser. Submit the official form by EOD December 18, 2026.

Review the AI assistance disclosure and all design decisions before the walkthrough. CI configuration is included but has not yet run on GitHub.
