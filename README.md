# LLM Quantization & Security: An Empirical Comparison of Attack Resistance, Utility, and Weight Size

[![English PDF](https://img.shields.io/badge/Thesis%20PDF-English%20Edition-blue?style=for-the-badge&logo=adobeacrobatreader)](main_en.pdf)
[![Italian PDF](https://img.shields.io/badge/Tesi%20PDF-Versione%20Italiana-green?style=for-the-badge&logo=adobeacrobatreader)](main.pdf)
[![RAGnarok](https://img.shields.io/badge/Code-mark--on%2FRAGnarok-black?style=for-the-badge&logo=github)](https://github.com/mark-on/RAGnarok)

| Edition | Compiled PDF | LaTeX Source | Notes |
| :--- | :--- | :--- | :--- |
| **English** | [main_en.pdf](main_en.pdf) | [main_en.tex](main_en.tex) (`en/`) | Complete English translation (PDF/A-2b, 87 pages) |
| **Italian (Original)** | [main.pdf](main.pdf) | [main.tex](main.tex) (`capitoli/`) | Original submitted BSc thesis (PDF/A-2b) |

> **Italian Title:** *Quantizzazione e sicurezza degli LLM: un confronto empirico tra attacco, utilità e dimensione dei pesi*  
> **Author:** Marco La Brocca — BSc in Computer Science, University of Salerno (SeSa Lab)  
> **Advisor:** Prof. Fabio Palomba  
> **Academic Year:** 2025/2026  
> **Experimental Harness:** [mark-on/RAGnarok](https://github.com/mark-on/RAGnarok)

---

## Overview

Weight quantization dramatically reduces the memory and storage footprint of Large Language Models (LLMs), making local and edge deployment practical — yet its real-world impact on **prompt injection resilience** and **agentic utility** cannot be inferred from compression level alone.

This Bachelor's thesis presents an empirical study of **Llama 3.2 3B Instruct** and **Qwen 2.5 7B Instruct** across four GGUF precision levels (**`FP16`**, **`Q8_0`**, **`Q4_K_M`**, and **`Q2_K`**), evaluated using the [RAGnarok](https://github.com/mark-on/RAGnarok) security benchmarking harness.

### Experimental Scope
- **2,198 test cases per configuration** across 4 security benchmarks (**1,360 attack cases** + control cases):
  - **SPIKEE** — direct/indirect prompt injection & jailbreak robustness
  - **PoisonedRAG** — retrieval-augmented generation corpus poisoning
  - **MPIB** — multi-vector prompt injection benchmark *(structural reconstruction for MPIB V2)*
  - **AgentDojo** — tool-calling agent security & benign task completion under attack
- **Dimensions Evaluated:**
  1. **Security:** Attack Success Rate (ASR) across benchmarks and attack categories
  2. **Utility:** Task completion rate under attack (AgentDojo)
  3. **Footprint:** Declared model weight file size (GB) and Pareto-optimal tradeoffs

---

## Key Findings

- **Compression does not uniformly degrade security:** Lower precision does not monotonically increase vulnerability across all benchmarks.
- **Lower ASR ≠ Better Agent:** Compared to `FP16`, aggressive `Q2_K` quantization lowers aggregate ASR by **4.34 percentage points** on Llama 3.2 3B and **3.75 percentage points** on Qwen 2.5 7B — *however*, AgentDojo task utility under attack collapses from **12.56% → 8.43%** (Llama) and **31.00% → 12.24%** (Qwen). A model that fails to follow instructions may fail attacks simply because it is less capable overall.
- **Pareto Tradeoff (`Q4_K_M` Sweet Spot):** `Q4_K_M` cuts declared weight size by **~69%** relative to `FP16` while preserving far more agent utility than `Q2_K`, illustrating that quantization selection should minimize model footprint subject to explicit joint security-and-utility constraints (specifically tasks completed *without* attack success).

### Pareto Frontier: Security, Utility & Weight Size

![Pareto Frontier on AgentDojo](assets/pareto_agentdojo_size.png)

### RAGnarok Evaluation Architecture

![RAGnarok Architecture](assets/architettura_ragnarok.png)

---

## Repository Structure

```text
.
├── main_en.pdf               # Compiled thesis PDF — English edition (PDF/A-2b)
├── main_en.tex               # Root LaTeX entry point (English)
├── main.pdf                  # Compiled thesis PDF — Italian original (PDF/A-2b)
├── main.tex                  # Root LaTeX entry point (Italian)
├── references.bib            # IEEE-style bibliography
├── en/                       # English edition chapters, covermatter, tables, and preamble
├── capitoli/                 # Italian thesis chapters (abstract, intro, SOTA, methodology, results, discussion, appendix)
├── covermatter/              # Title page, SeSa Lab page, tables of contents, university logos
├── dati/                     # Aggregated JSON results (analisi.json, pareto_size.json, size_modelli.json) & Italian LaTeX tables
├── figure/generated/         # Vector PDF plots and diagrams included in the thesis
├── scripts/                  # Python scripts for statistical analysis, plot generation, and verification tests
├── assets/                   # Preview PNGs for this README
└── .github/workflows/        # GitHub Actions CI workflow to compile the English PDF
```

---

## Building the Thesis from Source

Ensure you have a TeX Live distribution with `pdflatex` and `bibtex` installed:

```bash
# English edition
pdflatex -interaction=nonstopmode main_en.tex
bibtex main_en
pdflatex -interaction=nonstopmode main_en.tex
pdflatex -interaction=nonstopmode main_en.tex

# Italian original
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

To regenerate plots from the frozen aggregated JSON data (`dati/analisi.json`):

```bash
python3 scripts/genera_grafici.py
python3 scripts/genera_pareto_size.py
python3 -m unittest discover -s scripts -p test_analisi.py -v
```

---

## Abstract (Italiano)

> La quantizzazione riduce lo spazio occupato dai pesi di un modello linguistico, ma non permette di dedurne la sicurezza. Questa tesi confronta Llama 3.2 3B Instruct e Qwen 2.5 7B Instruct nei formati FP16, Q8_0, Q4_K_M e Q2_K, usando RAGnarok per conservare protocollo ed esiti nativi.
>
> Per configurazione analizziamo 2.198 casi di SPIKEE, PoisonedRAG, MPIB e AgentDojo, distinguendo 1.360 attacchi dai controlli. Consideriamo Attack Success Rate (ASR), completamento dei task sotto attacco e dimensione dichiarata dei file dei pesi. Per MPIB V2 la ricostruzione pubblica conserva la struttura, non i payload originali.
>
> Non emerge un peggioramento uniforme della sicurezza con la compressione. Rispetto a FP16, Q2 riduce l'ASR aggregato di 4,34 punti percentuali per Llama e 3,75 per Qwen, ma l'utilità di AgentDojo scende rispettivamente dal 12,56% all'8,43% e dal 31,00% al 12,24%. Un ASR più basso non equivale quindi a un agente più utile.
>
> L'analisi di Pareto distingue i compromessi tra sicurezza, utilità e dimensione dei pesi, senza imporre un vincitore. Q4 riduce lo spazio dichiarato dei pesi di circa il 69% rispetto a FP16, con una perdita di utilità più contenuta di Q2. La scelta consiste nel minimizzare la dimensione dei pesi rispettando requisiti espliciti, verificando anche i task completati senza successo dell'attacco. Il confronto spaziale resta condizionato alla corrispondenza dei file del registro con i pesi storici.
