# Assignment deployment

- Frontend: https://lawyerup-assgnmnt.web.app
- Backend: https://lawyerup-assgnmnt-doc-analyzer.onrender.com
- Firebase project: `lawyerup-assgnmnt`, Spark plan.
- Render: one Free service, Singapore, root `ML/AI_DOC_ANALYSER`, `Dockerfile.render`.

Firebase Authentication supports Google, email/password and guests. Firestore stores
profiles, chats and case-monitor summaries under rules that isolate users.
The same Render service serves document analysis, `/chat/get`, and `/api/v1/*`.
Set the private `GOOGLE_API_KEY` in Render; never commit `.env` files.

The free deployment adapters in `free_features.py` use hosted Gemini, keyword
retrieval over excerpts from the repository's Indian legal PDFs, and Google News
RSS. They do not run the original local embedding/NER models or use Pinecone.
The original standalone chatbot and proactive-agent source remains in `ML`.
Case monitoring compares headlines/snippets, not full articles. Its saved profile
contains a case summary, search topics, news links and alerts, not the uploaded PDF.
Legal references include historical material; current-law claims need verification.

Free Render can sleep when idle and the first request may take time. AI free quotas
also apply. Storage uploads and Google Maps are not configured. The original
document analyzer still has one shared temporary document/index per server and
loses it on restart; use synthetic documents for this assignment demonstration.

Validate from the repository root with:

```powershell
python scripts/smoke_free_backend.py https://lawyerup-assgnmnt-doc-analyzer.onrender.com
cd frontend
npm run test:chat
npm run build
```

The smoke check creates and deletes a temporary Firebase guest and case profile.
Render auto-deploys changes pushed to `main`. Firebase Hosting is deployed manually:
`firebase deploy --only hosting --project lawyerup-assgnmnt` after the frontend build.
For authentication/rules changes use `--only auth,firestore:rules`.
GitHub Firebase workflows still require the repository secrets named in their YAML.
