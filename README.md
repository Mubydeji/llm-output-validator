# LLM Output Validator: Medical Record Extraction
### Evaluating the Quality of AI-Extracted Clinical Data

![CI](https://github.com/Mubydeji/llm-output-validator/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.11+-blue)
![Gemini](https://img.shields.io/badge/Gemini-LLM%20API-orange)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Complete-brightgreen)

---

## Overview

Healthcare organisations are increasingly using Large Language Models to extract
structured data from unstructured clinical notes. Before this data enters any
pipeline or dashboard, its quality must be validated systematically.

This project builds a complete validation framework that sends unstructured clinical
notes to a Gemini model, captures structured JSON extractions, and validates
every field against ground truth using clinically appropriate rules.

---

## Research Question

> *Which fields does the LLM extract reliably, which does it miss or hallucinate,
> and what does that mean for the integrity of a clinical data pipeline?*

---

## Dataset

- 20 hand-crafted unstructured clinical notes covering a range of complexity levels
- Notes range from clean and well-structured to ambiguous, incomplete, and poorly formatted
- 9 of 20 notes contain intentional missing fields (no name, no date, no follow-up)
- Each note has a corresponding ground truth record for validation scoring
- Domain: Clinical medicine, Nigerian hospital and PHC setting

---

## Methodology

### 1. Prompt Engineering
A structured extraction prompt instructed the model to:
- Extract 11 specific fields per note
- Return only valid JSON with no additional text
- Return null for missing fields rather than guessing
- Convert follow-up duration to days consistently

### 2. LLM Extraction Pipeline
- The results below come from llama-3.3-70b-versatile on the Groq API, which Groq retired on 16 August 2026. They are kept for the record. The code now uses Gemini, and the 20 notes have not been rerun yet on Gemini (see "Run it again").
- Temperature: 0.0 for deterministic outputs
- 20 notes processed sequentially with parse error handling
- 20/20 notes parsed successfully on first pass

### 3. Validation Framework
Four validation functions covering all field types:
- **String fields**: Case-insensitive match on words, ignoring punctuation (≥50% of the true words found)
- **Numeric fields**: Exact match with ±1 tolerance
- **Float fields**: Exact match with ±0.2 tolerance
- **List fields (medications)**: Drug name match per item (see the rules below)

Each field scored as: `correct`, `wrong`, `missing`, or `hallucinated`

Medication rules:

| Model returned | Result |
|---|---|
| No medicines, and the note lists none | correct |
| No medicines, but the note lists some | missing |
| Medicines, but the note lists none | hallucinated |
| Every listed medicine plus one the note does not list | hallucinated |
| Some or none of the listed medicines | wrong |

Two rules differ from the first version. A medication list with no match used to score "missing", but the model did return medicines, so it now scores "wrong". String matching used to count "Sepsis," and "Sepsis" as different words, so punctuation is now ignored. The old results below used the earlier rules.

---

## Run it again

```
export GEMINI_API_KEY=your-key
make rerun
```

This sends the 20 notes in `data/notes.json` to the model, saves every raw answer to `data/results/<model>_<date>.json` with the model name, date and prompt hash, and prints the scores and every failure. `python -m llm_validator report FILE` scores a saved run without calling the API. The model comes from `LLM_MODEL` (default `gemini-3.6-flash`), so a retired model needs a settings change, not a code change. `LLM_THINKING` sets the reasoning level (default `LOW`, since extraction needs little reasoning; `off` keeps the model default). Tests use a fake model and never call the API. CI runs them on Python 3.11 to 3.13, scans the history for secrets and checks that no AI tool is named as author.

The live app reads `GEMINI_API_KEY` (and optionally `LLM_MODEL`) from Streamlit secrets.

---

## Results (llama-3.3-70b-versatile, Groq, earlier scoring rules)

### Overall Performance

| Metric | Value |
|---|---|
| Notes evaluated | 20 |
| Fields evaluated | 220 |
| Mean score | 97.7% |
| Median score | 100.0% |
| Perfect scores | 15 / 20 |
| Hallucinations | 0 / 220 |

### Field-Level Accuracy

| Field | Accuracy | Failures |
|---|---|---|
| patient_name | 100% | 0 |
| gender | 100% | 0 |
| age | 100% | 0 |
| visit_date | 100% | 0 |
| blood_pressure | 100% | 0 |
| heart_rate | 100% | 0 |
| temperature | 100% | 0 |
| medications | 100% | 0 |
| diagnosis | 95% | 1 |
| follow_up_days | 95% | 1 |
| chief_complaint | 85% | 3 |

---

## Failure Analysis

All 5 failures were medium risk. Zero hallucinations detected.

**chief_complaint (3 failures)**
- CN006: Model returned null for a routine review visit with no acute complaint
- CN013: Model extracted "unconscious" but dropped "no history available"
- CN018: Model extracted cause of presentation but omitted specific injuries

**diagnosis (1 failure)**
- CN005: Model included clinical commentary, "Sepsis, likely urinary source" instead of "Sepsis"

**follow_up_days (1 failure)**
- CN017: Model returned 120 days instead of 28, confused PCV repeat timing with follow-up schedule

---

## Pipeline Recommendations

**Deploy with confidence, 100% accuracy fields:**
patient_name, gender, age, visit_date, blood_pressure, heart_rate, temperature, medications

**Flag for human review:**
chief_complaint, diagnosis, follow_up_days

**Post-processing rules:**
1. Strip trailing commentary from diagnosis field
2. Default chief_complaint to "routine review" for notes with no acute complaint
3. Validate follow_up_days against note text to catch unit conversion errors

---

## Key Findings

- Zero hallucinations across 220 fields, the model did not fabricate any clinical values
- Structured prompt engineering with explicit null instructions prevented confabulation entirely
- The model struggles most with chief_complaint in ambiguous or incomplete notes
- follow_up_days errors stem from unit conversion confusion, fixable with post-processing
- 8 of 11 fields are pipeline-ready without human review

---

## Tools and Libraries

| Tool | Purpose |
|---|---|
| Python | Core language |
| Gemini API | LLM inference in the code and the live app (the results above used llama-3.3-70b-versatile on Groq) |
| Pandas, Matplotlib, Seaborn | Analysis and plots in the notebook (`requirements-analysis.txt`) |
| pytest | Offline tests |

---

## Author

**Mubarak Adesola Adedeji**
Data Analyst | Python · SQL · R · Power BI
[LinkedIn](https://linkedin.com/in/mubarak-adedeji-776804273) · [GitHub](https://github.com/Mubydeji)

---

## License

MIT License, free to use, adapt, and build on with attribution.
