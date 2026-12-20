# RAG Knowledge Assistant with Controlled Fallbacks

Search a small reference collection, read the candidate quotation and check when the system withholds an answer. For a different corpus, switch to the document workspace.

[MiniLM L6 · int8](study.py) · SQuAD 1.1 · [Command-line guide](guide/cli.md) · [Run locally](#run-locally)

![RAG Knowledge Assistant with Controlled Fallbacks — Ask](guide/screenshots/ask.jpg)

## Trace a quote back to an article

Ask a question about Super Bowl 50, then repeat it at a higher similarity threshold. Open the article link to see which questions share a best match and the score for each. For your own text, use **My documents** to extract passages, a summary and action items.

![RAG Knowledge Assistant with Controlled Fallbacks — Source ledger](guide/screenshots/source-ledger.jpg)

## My documents

Choose a task, upload text documents or edit the examples and enter a question. Check the quoted passage and file location. A fallback means you need more evidence or a clearer question.

![RAG Knowledge Assistant with Controlled Fallbacks — My documents](guide/screenshots/my-documents.jpg)

See the [CLI guide](guide/cli.md) for inputs, commands and optional dependencies.

## When the assistant holds back

The reference desk ranks the first paragraphs of 24 SQuAD articles with MiniLM. Short questions and weak matches trigger fallback decisions. A similarity score cannot verify a claim. The local document workflow uses a separate retrieval method and its own thresholds.

### Included reference run

**Questions** 1 · **Answer** 1 · **Sources** 24

The [reference report](reference.json) opens before the first run. Screenshots show fresh local runs. Measurements can vary between machines.

### Files to keep

The CSV preserves the question, decision, quotation, article and cosine similarity. Document runs also produce answer.md for the selected task. Use the saved-run menu to reopen a result. Download the files you need before deleting a run or signing out.

## Run locally

Use Python 3.12 in a fresh environment. The first setup needs internet access for packages and checksum-verified assets.

~~~sh
git clone https://github.com/MudassirAbbass/RAG-Knowledge-Assistant.git
cd RAG-Knowledge-Assistant
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-service.txt
python fetch_assets.py
python server.py
~~~

On Windows, run `Setup.cmd` once and then `Start.cmd`. In PowerShell, the activation command is `.\.venv\Scripts\Activate.ps1`.

Open [localhost on port 8924](http://127.0.0.1:8924/). The service binds to loopback by default. Set `PORT` to change the port. In VS Code, open [RAG-Knowledge-Assistant.code-workspace](RAG-Knowledge-Assistant.code-workspace) and use **Terminal → Run Task** after setup.

## Verification

Run `python -m unittest -v` for the 13 Python tests. To exercise the interface, keep the local server running on its default port. In a second terminal at the repository root, run the following with Node.js and npm installed.

~~~sh
npm install --no-save --package-lock=false playwright
npx playwright install chromium
node tests/workflow.cjs
~~~

The browser test runs **Ask**, opens **Source ledger**, submits the example in **My documents**, downloads an artifact and checks saved results and narrow-screen layout. It removes its test runs on success. Set `CAPTURE=1` to refresh the three screenshot files.

## Code and storage

- [frontend/](frontend/) contains the browser interface. [server.py](server.py) serves it with Flask and Waitress, manages sessions and indexes runs in SQLite.
- [study.py](study.py) runs MiniLM L6 · int8 on SQuAD 1.1. [fetch_assets.py](fetch_assets.py) defines asset URLs and SHA-256 checks.
- [app.py](app.py) handles inputs for **My documents**. [main.py](main.py) is the corresponding CLI. Run `python app.py` for that workflow alone.
- Local assets live in `assets/`. Service files stay under `outputs/service/` unless `DATA_DIR` is set. The browser cookie identifies the session. The service retains up to 50 runs per session and cleans expired runs after seven days. Files are unencrypted. Use non-sensitive data only.

The [Dockerfile](Dockerfile) uses internal port 8080 and `/data`. For private network hosting, configure `WORKSPACE_KEY` with at least 24 random characters, terminate TLS, enable `SECURE_COOKIES=1` and use one process per writable data directory. The shared key is a workspace gate. It does not provide per-user accounts. `PUBLIC_DEMO=1` restricts custom uploads when no key is set.

## Data and model credits

- [SQuAD 1.1](https://rajpurkar.github.io/SQuAD-explorer/), Rajpurkar et al., CC BY-SA 4.0. The evaluation samples the first paragraph of each of 24 development articles from Wikipedia. Excerpts, queries and derivative dataset material in the sample report retain the source licence.
- [Xenova MiniLM](https://huggingface.co/Xenova/all-MiniLM-L6-v2), quantized all-MiniLM-L6-v2 from sentence-transformers. Attention-masked mean pooling, 128-token limit, unit normalization.
- Model and dataset downloads are pinned by SHA-256. Upstream licences and attribution requirements continue to apply. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
