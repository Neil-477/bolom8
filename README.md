# BloomGuard AI

A beginner-friendly Streamlit + SQLite prototype for tracking the same chilli-flower cluster over time using a Bloom Passport.

## Run on Windows

1. Install Python 3.10 or newer from https://www.python.org/downloads/
2. Extract the `BloomGuard_AI` folder.
3. Open Command Prompt in that folder.
4. Create and activate a virtual environment:

```bat
py -m venv .venv
.venv\Scripts\activate
```

5. Install dependencies:

```bat
pip install -r requirements.txt
```

6. Start the website:

```bat
streamlit run app.py
```

Streamlit opens the local website in your browser (usually http://localhost:8501).

## Run on macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Project structure

```text
BloomGuard_AI/
├── app.py
├── database.py
├── history.py
├── reports.py
├── requirements.txt
├── README.md
├── uploads/
└── bloomguard.db   # created automatically on first run
```

## Notes

- Images and the SQLite database are stored locally in this folder.
- Back up the complete folder to preserve all passports and photos.
- Deleting a passport also deletes its observation records and stored image files.
- The optional demo loader creates BG-001 with clearly labelled generated illustrations, not real field evidence.
- Image checks are simple quality hints only. They are not disease detection.
- Statuses are manually selected and never AI predictions.
- The optional Kannada choice currently provides a small set of essential helper labels; the main workflow remains in English.

## Troubleshooting

- If `streamlit` is not recognised, activate the virtual environment and run `python -m streamlit run app.py`.
- If the page does not open automatically, visit `http://localhost:8501`.
- Keep the terminal window open while using the application.
