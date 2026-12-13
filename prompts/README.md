# AI Prompt & Chat History Policy

Per the Incubyte assessment requirements, **all original, unedited AI chat sessions** used during this assessment must be placed in this `prompts/` directory before final submission.

> **Important:** Do **not** summarize, edit, or rewrite AI chat histories. Redact only personal credentials, API keys, or local machine paths if present.

## How to Export and Place Your Chat Histories

### 1. ChatGPT
1. Open the ChatGPT conversation(s) used for this project.
2. Either:
   - Use **Share -> Create link** and save the public share URLs in `prompts/chatgpt-links.txt`, **or**
   - Export your ChatGPT data (**Settings -> Data controls -> Export data**) and copy the relevant conversation `.json` or `.md` file(s) directly into `prompts/` (for example, `prompts/chatgpt-session-1.json`).

### 2. Gemini
1. Open the Gemini conversation(s) used for this project.
2. Either:
   - Use **Share -> Create public link** and save the link(s) in `prompts/gemini-links.txt`, **or**
   - Copy the complete, unedited conversation transcript into `prompts/gemini-session-1.md` (or `.txt`), clearly naming the tool.

## Git Commit Co-Authorship Format

For every commit where AI assistance was used (for generating boilerplate, writing tests, debugging, or refactoring), include **two blank lines** followed by a `Co-authored-by:` trailer at the end of the commit message:

```text
git commit -m "feat(bookings): fix unit_ticket_price snapshot and partial cancellation

Used AI assistance to review transaction locking and write initial test cases,
then verified business logic and database constraints.


Co-authored-by: <AI Tool Name> <tool-noreply-email>"
```

Replace `<AI Tool Name>` and `<tool-noreply-email>` with the actual tool name and official trailer format you used (for example, the co-author trailer format shown in the assessment PDF).
