# media-wiki-rag
Searching Information in a Media-Wiki via LLM! \
A Python pipeline that turns [MediaWiki](https://www.mediawiki.org/) pages into a searchable knowledge base and lets you ask questions about them with an LLM.
It supports two setups:
- **Open WebUI** — download wiki content and sync it to an Open WebUI knowledge base
- **Local RAG** — chunk, embed, and query wiki content locally with Ollama and SQLite (no cloud API required)
The repo includes example wiki pages in `data/wiki_context/` so you can try the local flow without your own MediaWiki instance.

[https://github.com/nehsch-8/media-wiki-rag.git](https://github.com/nehsch-8/media-wiki-rag.git)

## Project Architecture
This project may run on any Windows or Linux PC or laptop.
+ The project is implemented using **uv**. Run `uv sync` from the project dir to initialize.
+ There are two usages available: 
  + Integrating the RAG search with Open WebUI. See: [Open WebUI RAG](#open-webui-rag)
  + Running a local RAG application. See: [Loca RAG](#loca-rag)
+ Pandoc must be available (Required for wiki → markdown conversion in Step 1). Install e.g. from [pandoc.org](https://pandoc.org/)

## Open WebUI RAG
This is the simpler version of the Media Wiki RAG project, because it assumes that there is already a **Open WebUI** installation running and providing most of the RAG architecture.

### Getting Started
1. Make sure you have **Open WebUI** running and it is reachable in your network.
2. For the Media Wiki download **Pandoc** must be available to `pypandoc` (see [Project Architecture](#project-architecture))
3. Initialize the project: `uv sync`
4. Configure your project:
   - **Secrets** (required):
     - Copy `src/config/secrets/secrets_plain_template.yaml` to `src/config/secrets/secrets_plain.yaml`
     - Fill in `LLM_API_BASE` (Open WebUI API URL, no trailing slash)
     - Fill in `LLM_API_KEY` (Open WebUI API token)
     - Fill in `WIKI_API_URL` (MediaWiki API endpoint, e.g. `http://your-wiki/api.php`)
     - Fill in `WIKI_BASE_URL` (MediaWiki base URL, e.g. `http://your-wiki/index.php`)
     - Encrypt once: `uv run python src/config/secrets/secrets_encrypt.py src/config/secrets/secrets_plain.yaml`
     - This creates `secrets_encrypted.yaml` and `secret.key` (keep `secret.key` safe)
   - **`src/config/config_project.py`** (required — Open WebUI settings only):
     - **Wiki configuration:** edit `PAGE_MODE` and if needed `PAGE_TITLES` with the MediaWiki pages to download
     - **Open WebUI:** set `LLM_KNOWLEDGE_BASE_NAME` to the knowledge base name shown in Open WebUI (default: `MediaWiki`)
     - *Ignore the `LOCAL LLM` and `LOCAL RETRIEVAL` sections — those are for [Local RAG](#loca-rag) only*
   - **`src/config/config_paths.py`** (optional): adjust data/model paths only if you do not use the defaults
5. Test run the RAG creation: `uv run python full_knowledge_base_update.py`
6. Open the Open WebUI chat interface, add the *MediaWiki* knowledge base (it should now be in the dropdown) and try asking the LLM something about it.
7. Prepare daily/weekly knowledge base updates using the prepared scripts in `scripts/`


### Structure
#### Main Application Entry Points
| File | Usage | Notes |
| ---- | ----- | ----- |
| full_knowledge_base_update.py | Best: run through scripts in `scripts/` | Main entry for Open WebUI Media Wiki RAG. Downloads Media Wiki pages and re-uploads them as "Knowledge Base" for Open WebUI. |
| scripts/windows/run_knowledge_base_update.bat | `.\scripts\windows\run_knowledge_base_update.bat` or Task Scheduler | Scheduled/manual run on Windows |
| scripts/debian/run_knowledge_base_update.sh | `./scripts/debian/run_knowledge_base_update.sh` or cronjob, systemd... | Scheduled/manual run on Linux |

#### Configuration
Regular Configuration
| File | Usage | Notes |
| ---- | ----- | ----- |
| src\config\config_paths.py | Adjust config to your setup before first use. | Configuration for local paths |
| src\config\config_project.py | Adjust config to your setup before first use. | General project configurations |

Secret Configuration
| File | Usage | Notes |
| ---- | ----- | ----- |
| src\config\secrets\secrets_encrypt.py | `uv run python .\src\config\secrets\secrets_encrypt.py path-to-your-secrets.yaml` | Run once before first use to encrypt your secrets (access keys etc.) |
| src\config\secrets\secrets_plain_template.yaml | - | Template for your secrets file. Copy, rename and fill out before first use.|
| src/config/secrets/secrets_encrypted.yaml | - | Created by secrets_encrypt.py — required at runtime |
| src/config/secrets/secret.key | - | Created by secrets_encrypt.py — required at runtime |
 


## Local RAG
### Local LLM (Prerequisite)
This project uses a local llm.
To run the llm, the **ollama** engine was installed with:
`curl -fsSL https://ollama.com/install.sh | sh`

Ollama server must be running. Start it with:
`ollama serve`

Then the python ollama SDK was installed with:
`uv add ollama`

To run the local LLM RAG application, run the three entry points below **in order** 
(after `uv sync` and with Ollama running).


### Getting Started
1. Make sure **Ollama** is installed and [Local LLM ](#local-llm-prerequisite)
2. For the Media Wiki download **Pandoc** must be available to `pypandoc` (see [Project Architecture](#project-architecture))
3. Initialize the project: `uv sync` (includes the `ollama` Python package)
4. Configure your project:
   - **Secrets** (only if you run Step 1 — wiki download):
     - Copy `src/config/secrets/secrets_plain_template.yaml` to `src/config/secrets/secrets_plain.yaml`
     - Fill in `WIKI_API_URL` and `WIKI_BASE_URL` (Open WebUI keys are not needed for Local RAG)
     - Encrypt once: `uv run python src/config/secrets/secrets_encrypt.py src/config/secrets/secrets_plain.yaml`
   - **`src/config/config_project.py`** (required — Local RAG settings):
     - **Wiki configuration** (Step 1 only): edit `PAGE_MODE` and, if needed, `PAGE_TITLES`
     - **Local LLM:** set `LOCAL_LLM_MODEL` to your Ollama model (default: `gemma2:2b`)
     - **Local retrieval:** set `RETRIEVAL_DEFAULT_MODEL` if you want a different embedding model (default: `intfloat/multilingual-e5-small`)
     - *Ignore the `OPEN WEBUI` section — that is for [Open WebUI RAG](#open-webui-rag) only*
   - **`src/config/config_paths.py`** (optional): adjust data/model paths only if you do not use the defaults
5. Run the pipeline **in order**:
   - `uv run python local_prepare_kb_files.py` — download wiki pages to markdown *(skip if `data/wiki_context/` already has `.md` files that you want to use)*
   - `uv run python local_knowledge_base_update.py` — Prepare RAG Database: chunk, embed, build `data/rag_local.db`
   - `uv run python local_llm_rag_app.py` — interactive RAG Q&A with local LLM using the prepared context.
6. Ask a question about your wiki content and verify the answer cites the expected sources.

### Structure
#### Main Application Entry Points
| File | Usage | Notes |
| ---- | ----- | ----- |
| local_prepare_kb_files.py | `uv run python local_prepare_kb_files.py` | **Step 1:** Download MediaWiki pages as markdown into `data/wiki_context/` and clean stale entries from the wiki state DB. |
| local_knowledge_base_update.py | `uv run python local_knowledge_base_update.py` | **Step 2:** Chunk markdown files, compute embeddings, and store them in the local SQLite RAG database (`data/rag_local.db`). Requires Step 1 first. |
| local_llm_rag_app.py | `uv run python local_llm_rag_app.py` | **Step 3:** Interactive local Q&A app. Retrieves relevant chunks and generates answers via Ollama. Requires Step 2 and a running Ollama server. |

#### Configuration
Regular Configuration
| File | Usage | Notes |
| ---- | ----- | ----- |
| src\config\config_paths.py | Adjust before first use if needed. | Paths for `data/`, `models/`, and downloaded wiki markdown (`data/wiki_context/`). |
| src\config\config_project.py | Adjust before first use. | General project configurations e.g. model selections. |


Secret Configuration
| File | Usage | Notes |
| ---- | ----- | ----- |
| src\config\secrets\secrets_encrypt.py | `uv run python .\src\config\secrets\secrets_encrypt.py path-to-your-secrets.yaml` | Run once before first use to encrypt your secrets. Same flow as Open WebUI RAG. |
| src\config\secrets\secrets_plain_template.yaml | - | Template for your secrets file. Copy to `secrets_plain.yaml`, fill out Media Wiki part, then encrypt. |
| src/config/secrets/secrets_plain.yaml | - | Your plaintext secrets (gitignored). Needs at least `WIKI_API_URL` and `WIKI_BASE_URL` for Step 1. |
| src/config/secrets/secrets_encrypted.yaml | - | Created by `secrets_encrypt.py` — required at runtime. |
| src/config/secrets/secret.key | - | Created by `secrets_encrypt.py` — required at runtime. |

