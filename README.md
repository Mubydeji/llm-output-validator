# Checking AI answers on clinic notes

![CI](https://github.com/Mubydeji/llm-output-validator/actions/workflows/ci.yml/badge.svg)

Clinics may use AI models to pull details out of written notes. Someone needs to check those details before they are used. This project does that check.

**Try it:** [llm-output-validator.streamlit.app](https://llm-output-validator.streamlit.app)

## Data

20 sample notes that I wrote, set in Nigerian hospitals and primary health centres. No real patients. Some are tidy, some are messy, and 9 leave things out on purpose. Each has an answer sheet.

## How it works

The model is asked for 11 details from each note, and to leave a detail empty rather than guess. Each answer is then marked against the answer sheet:

| Mark | Meaning |
|---|---|
| correct | Matches the answer sheet |
| wrong | Does not match |
| missing | The note has it, the model left it out |
| hallucinated | The model gave something the note does not have |

Text matches when at least half of the true words appear. Whole numbers may differ by 1 and decimals by 0.2. A medicine list with an extra medicine counts as hallucinated.

## Results

These came from `llama-3.3-70b-versatile` on Groq, which Groq retired on 16 August 2026. The code now uses Gemini. A Gemini rerun on 20 December 2026 is not complete: 8 of 20 model calls failed. On the 12 notes scored, 131 of 132 details were right and none were made up. I also changed two marking rules since then: a wrong medicine list now counts as wrong, not missing, and punctuation is ignored.

| Measure | Result |
|---|---|
| Details checked | 220 |
| Average score per note | 97.7% |
| Notes with a perfect score | 15 of 20 |
| Made-up details | 0 |

Name, sex, age, visit date, blood pressure, heart rate, temperature and medicines were all correct. There were 5 errors:

- **Main complaint (3):** empty for a routine visit, left out "no history available", and left out some injuries.
- **Diagnosis (1):** added a comment ("Sepsis, likely urinary source" for "Sepsis").
- **Days to follow-up (1):** gave 120 instead of 28, taken from a vaccine date.

So a person should still check the main complaint, diagnosis and follow-up days.

## Run it again

```bash
export GEMINI_API_KEY=your-key
make rerun
```

This sends the notes in `data/notes.json` to the model and saves each answer, with the model name and date, in `data/results/`. `python -m llm_validator report FILE` scores a saved run without calling the model.

Set `LLM_MODEL` to change the model (default `gemini-3.6-flash`). `LLM_THINKING` sets how much it reasons (default `LOW`, or `off` for the model's own default). The live app reads the same key from Streamlit secrets.

Tests use a stand-in model. They run on Python 3.11 to 3.13 on every push, with a scan for leaked keys and a check of commit authors.

## Author

Mubarak Adesola Adedeji. [LinkedIn](https://linkedin.com/in/mubarak-adedeji-776804273), [GitHub](https://github.com/Mubydeji)

## Licence

MIT. You may use, change and build on this if you give credit.
