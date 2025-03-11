# RAG Knowledge Assistant with Controlled Fallbacks

## Open this project

This folder runs independently. Extract it completely. On Windows double-click Start.cmd. If Python packages are missing, use Setup.cmd to create a local virtual environment and install the base dependencies, then reopen Start.cmd. Python 3.11 or 3.12 is recommended. Where the installed Codex runtime is available, the launcher can use it directly. No other project directory is needed.

On any supported desktop, run these commands in this directory using the same Python environment.

~~~sh
python -m pip install -r requirements.txt
python app.py
~~~

The app opens in your browser on a loopback address. If it does not open, use the URL printed in the terminal. Keep the terminal open while working and press Ctrl+C to exit.

## Workflow

Choose a task, upload text documents or edit the examples and enter a question. Check the quoted passage and file location. A fallback means you need more evidence or a clearer question.

The initial page displays a saved example. Use **Analyze documents** for a new result. The browser saves each run under outputs/runs with separate input and result files. Previous runs reopens reports and does not restore input fields. The command line defaults to outputs. Only use trusted files. Uploads and results remain locally in plain text or their original format, including any partially completed run. For upload-enabled projects keep the batch below 32 MB.

## Verification

Run python -m unittest -v to exercise core functions, the local server, an end-to-end run and downloads. Tests use temporary folders. The base path is tested on Windows with Python 3.12. The supplied examples are for checking the workflow. They do not establish accuracy on a real dataset.

### Additional packages

The default mode works without the heavy ML stack. Optional engines require a compatible installation from optional.txt. Their numerical results have not been verified on the build computer. Use the same Python environment for the installation and app. On Windows after Setup.cmd use .venv\Scripts\python.exe -m pip install -r optional.txt.

For offline Word and PDF text support without FAISS install python-docx and pypdf. The PDF fixture test also uses reportlab.

## Command line

Answer questions by quoting retrieved sentences, extract tasks and produce a short, source-linked summary.

## Quick start

Run in this directory with Python 3.11 or 3.12. A virtual environment is recommended.

~~~sh
python -m pip install -r requirements.txt
python main.py
python -m unittest -v
~~~

The default run uses local examples. Results go in `outputs/`. Repeating a command can replace its reports. Use `--out DIRECTORY` to keep runs separate.

Install the additional backend dependencies in a separate environment with `python -m pip install -r optional.txt`.

## Use

~~~sh
python main.py ask "What is the parking fee?"
python main.py actions
python main.py summary
~~~

Summary selects a salient sentence per document up to five sources. Tasks use explicit English cues. Answers are extractive. Unsupported queries return a route and reason without an answer.

Supply a folder of UTF-8 text or Markdown files via --docs. Optional dependencies add PDF text, DOCX paragraphs, and --backend faiss for LangChain segmentation and FAISS inner product ranking over normalized term vectors. Plain text and DOCX locations use page 1. Scans need OCR first. Replace the fictional examples with your own files. The index is rebuilt in memory per run.

English lexical matching can miss paraphrases, cut sentences at chunk boundaries, and mistake keyword overlap for support. Numeric conflict detection is heuristic. Verify quotations and context before relying on them. No document instructions are executed.

If a partial match or missing sentence suggests a chunk boundary problem, the application retries a larger window once and records both decisions. English month or weekday disagreements can trigger clarification. Inspect evidence directly before using an answer.
