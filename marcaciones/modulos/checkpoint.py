# checkpoint.py
import json
from datetime import datetime
from config import CHECKPOINT_FILE

def read_checkpoint():
    """Lee el checkpoint. Si no existe, last_processed_date=None"""
    if not CHECKPOINT_FILE.exists():
        return {"last_processed_date": None}
    with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def write_checkpoint(last_processed_date, status="OK"):
    """Guarda checkpoint con fecha lógica (date o datetime) y last_run del servidor."""
    if hasattr(last_processed_date, "date"):  # datetime
        d = last_processed_date.date()
    else:  # date
        d = last_processed_date

    data = {
        "last_processed_date": d.strftime("%Y-%m-%d"),
        "last_run": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": status
    }
    CHECKPOINT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
