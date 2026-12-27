# Research Discovery

[한국어](README.ko.md) · [Install](#install) · [How it works](#how-it-works) · [What was tested](#what-was-tested)

Compare a research idea with its closest published work. Trace each important difference to a passage and see where the idea fits a target venue. Works with local agent tools that can run Python and read files.

```text
Compare two mmWave radar scenarios for ACM SenSys. What has already been
demonstrated? Link the closest papers, identify the sections that matter,
and separate confirmed differences from open questions. Answer in English.
```

## Install

Use macOS or Linux with Python 3.11, Git, Bash and curl or wget. Install and sign in to your chosen agent separately. Review the [installer](tools/install.py) before running it.

```sh
git clone https://github.com/legojeon/research-discovery.git
cd research-discovery
```

Run the command for **one host**, then start a new agent session. Run another row to add a second host.

| Host | Install | Invoke | Default skill folder |
| --- | --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `./install.sh --target codex` | `$research-discovery` | `~/.codex/skills` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `./install.sh --target claude-code` | `/research-discovery` | `~/.claude/skills` |
| [Google Antigravity](https://antigravity.google/docs/skills/) | `./install.sh --target antigravity` | `/research-discovery` | `~/.gemini/config/skills` |

If you downloaded the release archive, unzip it and run the same command from the extracted folder. Use `sh install.sh` if executable permissions were lost. Prefix the command with `PYTHON=/path/to/python3.11` to select an interpreter. Codex and Claude Code respect absolute `CODEX_HOME` and `CLAUDE_CONFIG_DIR` overrides respectively. The Antigravity target is for Google's local agent, separate from Gemini chat and Gems.

### Verify or update

```sh
./install.sh --target claude-code --dry-run
./install.sh --target claude-code --check
```

- `--dry-run` prints paths without writing files. `--check` runs local dependency, hybrid retrieval and report checks after installation.
- The installer downloads a [pinned Microsoft ResearchStudio revision](https://github.com/microsoft/ResearchStudio/tree/e1aa159942687f5828b935eace36c02fb64ad7f3/ResearchStudio-Idea), installs the three Idea skills and this workflow, creates a shared virtual environment and downloads [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2). It verifies the archive and model assets with SHA-256. The cache, environment and model live under `~/.local/share/research-discovery`.
- Existing skill folders stop installation. After reviewing local edits, run `./install.sh --target claude-code --upgrade` to move all four existing skills into a backup beside the skills directory and replace them. Use your actual target. Move any nested `.env` files to a safe location first. Keep previous research folders separate. The shared environment is updated in place.
- To uninstall, move the installed `research-discovery`, `paper-search`, `idea-spark` and `scoop-check` folders out of the host's skills directory. Restore any previous folders from the backup. Keep the shared runtime until no host needs it.

### Search credentials

Use the host's secret configuration or set `OPENALEX_API_KEY` in the environment inherited by the agent. Both Microsoft search tools can also read a private `.env` in the **parent skills directory**, such as `~/.claude/skills/.env`. Edit it locally and restrict access to its owner. Preserve other entries. The installer never copies credentials between hosts. Other skills in that environment may also have access.

```dotenv
OPENALEX_API_KEY=replace_with_your_key
```

Never commit keys or paste them into prompts. The research process sends search terms and public identifiers to external services. Use public descriptions for unpublished ideas. Providers may require credentials or rate-limit requests. The workflow records coverage gaps.

## How it works

| Component | Responsibility |
| --- | --- |
| Microsoft Paper Search | Collect literature across sources and preserve the results. |
| Microsoft Idea Spark | Develop a distinct hypothesis for each direction with its native validation. |
| Microsoft Scoop Check | Compare the proposed task and mechanism against close competitors. |
| Research Discovery | Coordinate those runs, rerank papers locally, check citations and passages, and connect the remaining differences to official venue guidance and published examples. |

The [runbook](skills/research-discovery/references/run.md) describes the evidence record and isolated workspaces. The host agent carries out the research. The Python scripts support it. Full runs can take substantial time and model quota. Start with one question. Reports default to Korean unless requested otherwise.

Hybrid retrieval combines title BM25 and MiniLM using reciprocal rank fusion. Each original result stays available. Registry checks compare DOI or arXiv metadata with the supplied title. The local text check locates a quoted passage and detects changed extractions. It cannot establish that the passage supports an interpretation. A search with no matches does not establish novelty. The workflow does not rank ideas or estimate acceptance chances.

## What was tested

Local smoke tests on Apple Silicon macOS and Python 3.11. Linux and authenticated end-to-end model runs across hosts have not been verified.

| Test | Result |
| --- | --- |
| Codex and Claude Code discovery | Both listed all four installed skills. |
| Antigravity CLI | Installation and local scripts passed. Authentication was required before verifying skill discovery. |
| Search and extraction | All three layouts returned the same ranking for five live Crossref results and a saved 24-paper radar search. The PDF helper extracted text from a public arXiv paper. |
| Offline tests | `python3.11 -B -m unittest discover -s tests` checks synthetic evidence, retrieval, installation safety and recovery. |

These checks measure software behavior. Research quality depends on the model, accessible literature and source interpretation. No historical study records or credentials ship with the release.

## License

[MIT](LICENSE) covers this project's code and documentation. This independent project downloads Microsoft skills at installation and preserves their original notices. See [third-party notices](THIRD_PARTY.md).
