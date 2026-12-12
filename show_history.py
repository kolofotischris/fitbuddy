"""Δείχνει τι έχει αποθηκευτεί στη βάση (πίνακας sets), για να ελέγχεις ότι οι καταγραφές μπήκαν.

Χρήση:  python show_history.py
Στο Docker:  docker compose exec api python show_history.py
"""
import history

rows = history.all_entries()
print(f"Βάση: {history.db_path()}  |  πίνακας: sets  |  {len(rows)} γραμμές (νεότερες πρώτα)\n")
print(f"{'id':>3}  {'day':<10}  {'exercise':<22} {'sets':>4} {'reps':>4} {'weight_kg':>9} {'rpe':>4}")
for r in rows:
    print(f"{r['id']:>3}  {r['day']:<10}  {r['exercise']:<22} {str(r['sets']):>4} {str(r['reps']):>4} "
          f"{str(r['weight_kg']):>9} {str(r['rpe']):>4}")
if not rows:
    print("(κενή: δεν έχει καταγραφεί προπόνηση ακόμη)")
