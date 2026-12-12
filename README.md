# FitBuddy

Βοηθός προπόνησης για αθλούμενους: καταγράφει προπονήσεις από ελεύθερο κείμενο σε δομημένη μορφή (Pydantic), απαντά σε ερωτήσεις για ασκήσεις και προτείνει την επόμενη προπόνηση μέσω agent με εργαλεία.

Ευαίσθητα μηνύματα (υγεία, τραυματισμοί, σωματικά στοιχεία) επεξεργάζονται μόνο από τοπικό μοντέλο (gemma3:4b μέσω Ollama). Τα υπόλοιπα πάνε σε Claude μέσω LiteLLM.

Project για το μάθημα *AI for Developers* (ΚΕΔΙΒΙΜ ΟΠΑ). Όλα τα δεδομένα είναι συνθετικά.

- Scope: [Word](docs/Project_Scope_FitBuddy.docx) · [PDF](docs/Project_Scope_FitBuddy.pdf)
- Τα αρχεία με λίγα λόγια: [docs/files.md](docs/files.md)
- Stack: FastAPI · LiteLLM · Pydantic · Ollama (gemma3:4b) · Claude · SQLite · Docker Compose

## Κατάσταση

| Βήμα | Τι | Κατάσταση |
|---|---|---|
| 1 | Σκελετός: FastAPI, LiteLLM, Pydantic σχήματα, Docker | ✅ |
| 2 | Έλεγχος ευαισθησίας πρώτα στο τοπικό μοντέλο, μόνο τα μη ευαίσθητα στο Claude | ✅ |
| 3 | Agent με εργαλεία (1RM, όγκος, βιβλιοθήκη ασκήσεων, ιστορικό SQLite, αύξηση φορτίου από κώδικα) | ✅ |
| 4 | Eval set ≥10 δοκιμών με σκορ | ✅ |
| 5 | Απλή σελίδα chat | ⏳ |

Κάθε μήνυμα περνά **πρώτα** από τον έλεγχο απορρήτου (`privacy.py`), που τρέχει μόνο τοπικά: λέξεις-κλειδιά στον κώδικα και μετά το gemma3:4b. Αν το μήνυμα είναι ευαίσθητο, απαντά το gemma3:4b και το μήνυμα δεν φεύγει ποτέ προς το cloud. Αλλιώς απαντά το Claude. Αν ο τοπικός έλεγχος αποτύχει, το μήνυμα μένει τοπικά.

Για τα μη ευαίσθητα μηνύματα δουλεύει ο **agent με εργαλεία**, σε τρία βήματα: (1) το μοντέλο διαβάζει το μήνυμα και το μετατρέπει σε δομημένα πεδία, (2) ο **κώδικας** διαλέγει και τρέχει τα εργαλεία (1RM, όγκος, αναζήτηση στη βιβλιοθήκη, ιστορικό SQLite, κανόνας αύξησης φορτίου +2,5 κιλά, σταθερά προγράμματα αρχαρίων), (3) το μοντέλο μόνο εξηγεί τα αποτελέσματα. Το μοντέλο δεν υπολογίζει ποτέ αριθμούς. Τα ευαίσθητα μηνύματα δεν περνούν από εργαλεία και δεν αποθηκεύονται.

## Τρόπος Α: Docker (το πιο απλό)

Χρειάζεται μόνο [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```
git clone https://github.com/kolofotischris/fitbuddy
cd fitbuddy
copy .env.example .env        (Linux/macOS: cp .env.example .env)
```

Ανοίξτε το `.env` και γράψτε το δικό σας κλειδί μετά το `ANTHROPIC_API_KEY=` (χωρίς κενά και εισαγωγικά). Χωρίς κλειδί δουλεύουν μόνο τα ευαίσθητα μηνύματα (τοπικά). Τα υπόλοιπα επιστρέφουν 503.

```
docker compose up --build
```

Την πρώτη φορά κατεβαίνει το gemma3:4b (~3 GB). Μετά ανοίξτε http://localhost:8000/docs → **POST /chat** → *Try it out*.

## Τρόπος Β: Τοπικά με Python

1. Εργαλεία: Python 3.11+ και [Ollama](https://ollama.com). Στα Windows: `winget install -e --id Python.Python.3.13` και `winget install -e --id Ollama.Ollama`.
2. Τοπικό μοντέλο (μία φορά): `ollama pull gemma3:4b`
3. Περιβάλλον:
   ```
   python -m venv .venv
   .venv\Scripts\activate          (Linux/macOS: source .venv/bin/activate)
   pip install -r requirements.txt
   ```
   Στο PyCharm: File → Open → τον φάκελο → *Create a virtual environment using requirements.txt*.
4. Κλειδί: `copy .env.example .env` και συμπληρώστε το `ANTHROPIC_API_KEY`.
5. Έλεγχος: `python check.py` (δείχνει αν βρήκε κλειδί, ποτέ την τιμή του).
6. Εκτέλεση:
   ```
   python ask.py "Ποιους μύες δουλεύει το deadlift;"                      (→ cloud)
   python ask.py "Πονάει το γόνατό μου μετά τα squat, ζυγίζω 95 κιλά"      (→ local)
   python ask.py "Ποιο είναι το 1RM μου αν σήκωσα 100 κιλά για 5;"         (→ εργαλείο 1RM)
   python run_eval.py                (οι 10 δοκιμές του scope με σκορ, λίγα σεντ)
   python seed_history.py            (συνθετικό ιστορικό: squat 3x8 με 80)
   python ask.py "Τι να κάνω στην επόμενη προπόνηση ποδιών;"               (→ 82,5 κιλά)
   uvicorn app:app --reload          και μετά http://127.0.0.1:8000/docs
   pytest -v                         (δοκιμές χωρίς μοντέλο, κόστος 0)
   ```

## Ρυθμίσεις: settings.env και .env

- **`settings.env`**: μοντέλα και ρυθμίσεις, με **ψεύτικα** κλειδιά. Μπαίνει στο git.
- **`.env`**: **μόνο** τα αληθινά κλειδιά. Είναι στο `.gitignore` και στο `.dockerignore`.
- Ο κώδικας διαβάζει πρώτα το `settings.env` και μετά το `.env` με `override=True`, οπότε τα αληθινά κλειδιά αντικαθιστούν τα ψεύτικα.

Αλλαγή μοντέλου: `MODEL` (cloud) και `MODEL_LOCAL` (Ollama) στο `settings.env`, σε μορφή LiteLLM (π.χ. `anthropic/claude-haiku-5-5`, `ollama_chat/gemma3:4b`).

## Αρχεία

Για κάθε `.py` υπάρχει ένα `.txt` με το ίδιο όνομα: τι κάνει και πώς το τρέχετε.

| Αρχείο | Τι κάνει |
|---|---|
| schemas.py | Τα σχήματα Pydantic: ChatResponse, WorkoutLog, ExerciseEntry (scope, ενότητα 6) |
| llm.py | `ask_structured`: δομημένη κλήση μοντέλου μέσω LiteLLM, με δεύτερη προσπάθεια αν το JSON δεν είναι έγκυρο |
| privacy.py | `check_sensitive`: είναι το μήνυμα ευαίσθητο; Μόνο τοπικά (λέξεις-κλειδιά + gemma3:4b) |
| tools.py | Τα εργαλεία: αναζήτηση ασκήσεων, 1RM, όγκος, κανόνας αύξησης φορτίου, προγράμματα |
| history.py | Το ιστορικό προπονήσεων σε SQLite |
| seed_history.py | Συνθετικό ιστορικό για δοκιμή |
| fitbuddy.py | `chat`: έλεγχος απορρήτου → local ή cloud (agent με εργαλεία) → ChatResponse |
| eval_cases.json | Οι 10 δοκιμές του scope με μετρήσιμα αναμενόμενα |
| run_eval.py | Τρέχει τις δοκιμές και δίνει σκορ, χρόνο και κόστος (`--only`, `--repeat`, `--model`) |
| data/exercises.json | Βιβλιοθήκη 30 ασκήσεων (συνθετική) |
| data/programs.json | 3 σταθερά προγράμματα αρχαρίων |
| app.py | Το API: `POST /chat`, `GET /health` |
| ask.py | Ένα μήνυμα από το terminal |
| check.py | Έλεγχος περιβάλλοντος |
| test_schemas.py | Δοκιμές σχημάτων χωρίς μοντέλο |
| test_privacy.py | Δοκιμές του ελέγχου απορρήτου χωρίς μοντέλο |
| test_tools.py | Δοκιμές των εργαλείων, του ιστορικού και του agent χωρίς μοντέλο |
| test_eval.py | Δοκιμές του ελέγχου του eval χωρίς μοντέλο |
| Dockerfile, docker-compose.yml | api + ollama |

## Απόρρητο και κόστος

- Ό,τι αφορά υγεία, τραυματισμούς ή σωματικά στοιχεία μένει στο τοπικό μοντέλο. Ο έλεγχος ευαισθησίας γίνεται πάντα πρώτα τοπικά.
- Το FitBuddy δεν δίνει ιατρικές συμβουλές· για πόνο ή τραυματισμό παραπέμπει σε γιατρό ή φυσικοθεραπευτή.
- Κόστος: 0 για το τοπικό μοντέλο, στόχος < 1 σεντ ανά μήνυμα στο Claude.
- Το `.env` δεν μπαίνει ποτέ σε git, zip, email ή chat. Αν διαρρεύσει κλειδί, ακυρώστε το αμέσως από την κονσόλα.
