
import json

from scripts.validator import validate_result
from scripts.evaluate import save_results,load_intents

with open("evaluations/results.json","r") as f:
    data=json.load(f)

results=data["results"]

for result in results:

    validation=validate_result(result)

    result.update(validation)

    print("\nIntent:",result["id"])
    print("Success:",validation["success"])
    print("Checks:",validation["checks"])
    print("Violations:",validation["violations"])
    if validation["manual_reviews"]:
        print("Manual review evidence:",validation["manual_reviews"])

report=save_results(
    results,
    len(load_intents())
)

print("\nFINAL REPORT")
print(json.dumps(report,indent=4))
