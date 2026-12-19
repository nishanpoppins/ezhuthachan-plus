# Ezhuthachan+

A minimal Malayalam writing corrector powered by a local multilingual instruction model. It returns a complete corrected draft that you can copy or use to replace your text.

## No hosted AI API

Ezhuthachan+ does not call Gemini, ChatGPT, or another hosted inference API, and needs no API key. A small Python server runs a quantized model locally on Apple Silicon. On the first correction it downloads the model weights and tokenizer from Hugging Face; after that they are cached locally. Your text is sent only to the local server at `127.0.0.1` and is not uploaded with the inference request.

The selected model is [`mlx-community/Qwen3-4B-Instruct-2507-4bit`](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit), a 4-bit MLX conversion of Qwen3. Qwen3 lists Malayalam among its supported languages. This general instruction model is asked to correct spelling, grammar, word choice, punctuation, and tense while preserving meaning. It can still make mistakes; review every result.

## Requirements

- macOS on Apple Silicon (M1 or newer)
- Python 3.10–3.12 (Python 3.12 recommended)
- Internet access for the first model download only
- About 3 GB of free disk space for the model and its cache
- 8 GB RAM minimum; 16 GB recommended

## Run locally

In a terminal, enter this project directory and run:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app_server.py
```

If `python3.12` is not found, install Python 3.12 from [python.org](https://www.python.org/downloads/) and retry. This computer currently has Python 3.15, which is outside the recommended range for the PyTorch dependency.

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The first correction may take a while while the model files download. Later runs use the local cache. Stop the server with `Ctrl+C`.

Keep that terminal window open while using the app. Do not open `index.html` by double-clicking it; the correction button needs the local server.

On Windows PowerShell, activate the environment with:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

Then use the same `pip install` and `python app_server.py` commands.

### If the app says it cannot reach the corrector

The local server is not running, or the page was opened directly from disk. Start `python app_server.py` in the project folder and visit `http://127.0.0.1:8000` in your browser. If the server reports missing packages, activate the virtual environment and run `python -m pip install -r requirements.txt`.

### Platform note

This project uses Apple's MLX runtime and currently runs on Apple Silicon Macs. It does not run with MLX on Windows, Linux, or Intel Macs.

## What the model does

The model generates a full corrected text draft. Use **Copy** to copy it or **Use this version** to place it in the editor. The original stays available until you choose to replace it. The model can correct spelling, grammar, punctuation, phrasing, and tense, but it may also miss mistakes or change intended meaning. The server blocks Hindi/Devanagari insertions when they were absent from the source. Always review the output.

Qwen is an independent model family, not a product of Google. General multilingual support does not guarantee expert Malayalam proofreading quality. Review dialectal, literary, technical, and code-mixed writing carefully.

## Files

```text
index.html       App interface
styles.css       Responsive Material-inspired design
app.js           Browser interactions
app_server.py    Local UI server and model inference
requirements.txt Python model dependencies
README.md        Setup and model notes
LICENSE          MIT license for this project
.gitignore       Excluded local files
```

## License

The app code in this repository is licensed under the MIT License. See [LICENSE](LICENSE). The downloaded Qwen3 model has separate license terms; review the [model card](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit) before using or redistributing its weights.
