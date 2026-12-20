# RAG Knowledge Assistant with Controlled Fallbacks command line

Run commands from the repository root. This guide covers **My documents** and its command-line equivalents. The model-backed interface uses `python server.py`.

Answer questions by quoting retrieved sentences, extract tasks and produce a short, source-linked summary.

## Quick start

Run in this directory with Python 3.11 or 3.12. A virtual environment is recommended.

~~~sh
python -m pip install -r requirements.txt
python main.py
python -m unittest test_app test_project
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
