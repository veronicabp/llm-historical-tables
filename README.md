# LLM Historical Tables

Replication code for *Can LLMs Credibly Transform the Creation of Panel Data from Diverse Historical Tables?* by Verónica Bäcker-Peral, Vitaly Meursault, and Christopher Severen.

The project uses multimodal large language models to turn scans of early twentieth-century U.S. state reports into a county-level panel of motor vehicle registrations. The pipeline detects table structure, extracts cell values, and aligns county names and vehicle categories across reports. The paper benchmarks the results against 50,653 human-transcribed cells across 364 grouped tables, using 285 tables for held-out evaluation. It then compares what the automated and human-transcribed data imply about the persistence of vehicle adoption and its relationship with population growth.

## Code and replication

- [`main.py`](main.py) and [`src/`](src/) contain the digitization, alignment, and evaluation code. The active `main.py` workflow compiles and compares saved model outputs with the gold standard.
- [`prompts/runs_and_prompts.csv`](prompts/runs_and_prompts.csv) records the model settings and prompts for each run. The pipeline reads this file from `data/LLM-data/data/methods_paper/meta/`.
- [`analysis.py`](analysis.py) generates the LaTeX evaluation tables. Run `python analysis.py --tables-only` from the repository root, with `--overleaf-tables` to specify a different destination.
- [`empirical/main.do`](empirical/main.do) reproduces the county registration figure and regression panels. Run `do empirical/main.do all` in Stata. See the [empirical instructions](empirical/README.md) for packages, input files, and output paths.

The replication scripts use a separate `LLM-data` directory containing the research inputs. Link it at `data/LLM-data` from the repository root.
