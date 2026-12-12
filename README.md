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
| 5 | Απλή σελίδα chat (http://localhost:8000/) | ✅ |

Κάθε μήνυμα περνά **πρώτα** από τον έλεγχο απορρήτου (`privacy.py`), που τρέχει μόνο τοπικά: λέξεις-κλειδιά στον κώδικα και μετά το gemma3:4b. Αν το μήνυμα είναι ευαίσθητο, απαντά το gemma3:4b και το μήνυμα δεν φεύγει ποτέ προς το cloud. Αλλιώς απαντά το Claude. Αν ο τοπικός έλεγχος αποτύχει, το μήνυμα μένει τοπικά.

Για τα μη ευαίσθητα μηνύματα δουλεύει ο **agent με εργαλεία**, σε τρία βήματα: (1) το μοντέλο διαβάζει το μήνυμα και το μετατρέπει σε δομημένα πεδία, (2) ο **κώδικας** διαλέγει και τρέχει τα εργαλεία (1RM, όγκος, αναζήτηση στη βιβλιοθήκη, ιστορικό SQLite, κανόνας αύξησης φορτίου +2,5 κιλά, σταθερά προγράμματα αρχαρίων), (3) το μοντέλο μόνο εξηγεί τα αποτελέσματα. Το μοντέλο δεν υπολογίζει ποτέ αριθμούς. Τα ευαίσθητα μηνύματα δεν περνούν από εργαλεία και δεν αποθηκεύονται.

## Τρόπος Α: Docker (το πιο απλό)

Χρειάζεται μόνο [Docker Desktop](https://www.docker.com/products/docker-desktop/) (πρόσφατη έκδοση, με Docker Compose 2.24 ή νεότερο).

```
git clone https://github.com/kolofotischris/fitbuddy
cd fitbuddy
copy .env.example .env        (Linux/macOS: cp .env.example .env)
```

Ανοίξτε το `.env` και γράψτε το δικό σας κλειδί μετά το `ANTHROPIC_API_KEY=` (χωρίς κενά και εισαγωγικά). Χωρίς κλειδί δουλεύουν μόνο τα ευαίσθητα μηνύματα (τοπικά). Τα υπόλοιπα επιστρέφουν 503.

```
docker compose up --build
```

Την πρώτη φορά κατεβαίνει το gemma3:4b (~3 GB). Μετά ανοίξτε τη σελίδα chat στο http://localhost:8000/. Το Swagger είναι στο http://localhost:8000/docs → **POST /chat** → *Try it out*.

Οι εντολές του Τρόπου Β τρέχουν και μέσα στο container, με πρόθεμα `docker compose exec api`, σε δεύτερο terminal:

```
docker compose exec api python run_eval.py
docker compose exec api python seed_history.py maria
docker compose exec api python show_history.py
```

Μετά από αλλαγή σε αρχείο κώδικα ξανατρέξτε `docker compose up --build`. Τερματισμός: `docker compose down` (κρατά το ιστορικό και το μοντέλο· με `-v` σβήνονται και τα δύο).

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
   python samples.py                 (τα 20 φανταστικά μηνύματα σε πίνακα: local/cloud, intent, εργαλεία)
   python seed_history.py            (συνθετικό ιστορικό: squat 3x8 με 80)
   python ask.py "Τι να κάνω στην επόμενη προπόνηση ποδιών;"               (→ 82,5 κιλά)
   python show_history.py            (τι έχει αποθηκευτεί στη βάση)
   uvicorn app:app --reload          και μετά http://127.0.0.1:8000/ (chat) ή /docs (Swagger)
   pytest -v                         (δοκιμές χωρίς μοντέλο, κόστος 0)
   ```

## Χρόνος απόκρισης

Ο έλεγχος απορρήτου τρέχει **πάντα πρώτα και τοπικά** (gemma3:4b), και μόνο μετά πάει το μήνυμα στο Claude. Είναι συνειδητή επιλογή: έτσι δεν φεύγει ποτέ ευαίσθητο μήνυμα προς το cloud, και ο έλεγχος δεν μπορεί να τρέχει παράλληλα με το cloud. Το κόστος είναι χρόνος:

- Ο χρόνος ενός μηνύματος προς το Claude = τοπικός έλεγχος + 2 κλήσεις στο cloud (ανάγνωση του μηνύματος, εξήγηση των αποτελεσμάτων).
- Εξαρτάται από τον υπολογιστή. Το Ollama της εφαρμογής (με GPU, αν υπάρχει) είναι πολύ πιο γρήγορο από το Ollama μέσα στο Docker, που τρέχει μόνο σε CPU.
- Την πρώτη κλήση μετά από ηρεμία το μοντέλο φορτώνεται ξανά στη μνήμη και αργεί περισσότερο.
- Το `run_eval.py` μετρά τον συνολικό χρόνο κάθε μηνύματος και ειδοποιεί αν ξεπεραστούν οι στόχοι του scope (cloud < 5s, local < 15s).

Μετρήσεις από το `python run_eval.py --repeat 3` (30 μηνύματα, όλα σωστά: 159/159 έλεγχοι, 0,77 σεντ ανά μήνυμα), συνολικός χρόνος με τον τοπικό έλεγχο. Ο στόχος του scope (< 5 s) πιάνεται οριακά: η πλειονότητα των μηνυμάτων βγαίνει 5 έως 7 s.

| Περιβάλλον | cloud (ανά μήνυμα) | local (ανά μήνυμα) |
|---|---|---|
| Ollama εφαρμογής (Windows) | 5 έως 7 s τυπικά (8,4 s το χειρότερο· η πρώτη κλήση, με φόρτωση μοντέλου, 22 s) | κάτω από το όριο των 15 s |
| Docker (CPU) | δεν έχει μετρηθεί· αισθητά πιο αργό, γιατί το Ollama τρέχει μόνο σε CPU | δεν έχει μετρηθεί |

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
| show_history.py | Τυπώνει τον πίνακα `sets` της βάσης |
| fitbuddy.py | `chat`: έλεγχος απορρήτου → local ή cloud (agent με εργαλεία) → ChatResponse |
| eval_cases.json | Οι 10 δοκιμές του scope με μετρήσιμα αναμενόμενα |
| run_eval.py | Τρέχει τις δοκιμές και δίνει σκορ, χρόνο και κόστος (`--only`, `--repeat`, `--model`) |
| samples.py | Στέλνει τα ~20 μηνύματα του `samples/messages.txt` και δείχνει πίνακα (local/cloud, intent, εργαλεία) |
| samples/messages.txt | 20 φανταστικά μηνύματα αθλητών |
| data/profiles.json | 3 φανταστικά προφίλ αθλητών με ιστορικό (`python seed_history.py maria`) |
| data/exercises.json | Βιβλιοθήκη 30 ασκήσεων (συνθετική) |
| data/programs.json | 3 σταθερά προγράμματα αρχαρίων |
| app.py | Το API: `POST /chat`, `GET /health`, και η σελίδα chat στο `/` |
| static/index.html | Η σελίδα chat (ένα αρχείο HTML, χωρίς εξωτερικές βιβλιοθήκες) |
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
