import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

def load_json(filename):
    with open(DATA_DIR / filename, "r", encoding="utf-8") as file:
        return json.load(file)

restaurants = load_json("restaurants.json")
dishes = load_json("dishes.json")

restaurant_map = {}
for r in restaurants:
    restaurant_map[r["id"]] = r

menu_map = {}
for d in dishes:
    rid=d["restaurant_id"]

    if rid not in menu_map:
        menu_map[rid]=[]
    menu_map[rid].append(d)



