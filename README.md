# FitBuddy

Βοηθός προπόνησης για αθλούμενους: καταγράφει προπονήσεις από ελεύθερο κείμενο σε δομημένη μορφή (Pydantic), απαντά σε ερωτήσεις για ασκήσεις και προτείνει την επόμενη προπόνηση μέσω agent με εργαλεία.

Ευαίσθητα μηνύματα (υγεία, τραυματισμοί, σωματικά στοιχεία) επεξεργάζονται μόνο από τοπικό μοντέλο (gemma3:4b μέσω Ollama). Τα υπόλοιπα πάνε σε Claude μέσω LiteLLM.

Project για το μάθημα *AI for Developers* (ΚΕΔΙΒΙΜ ΟΠΑ).

## Έγγραφα

- [Scope (Word)](docs/Project_Scope_FitBuddy.docx) · [PDF](docs/Project_Scope_FitBuddy.pdf)

## Stack (σχεδιασμός)

FastAPI · LiteLLM · Pydantic · Ollama (gemma3:4b) · Claude · SQLite · Docker Compose
