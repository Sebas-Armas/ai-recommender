import sys
from pathlib import Path
NOTEBOOK_DIR = Path().resolve()
BASE_DIR = NOTEBOOK_DIR.parent.parent
sys.path.append(str(BASE_DIR))
from utils import MongoHelper

places_col = MongoHelper("places")

# Actualizar todas las reviews procesadas para que sentiment sea null
places_col.update_many(
    {},
    {
        "$set": {
            "reviews.$[].sentiment": None,
            "reviews.$[].processed": False
        }
    }
)

print("All processed reviews updated with sentiment = null")
