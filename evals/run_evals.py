import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.rag import ask_question


def main():
    questions_path = Path(__file__).parent / "questions.json"
    questions = json.loads(questions_path.read_text())
    grounded = 0
    total_latency = 0
    total_tokens = 0
    results = []
    for item in questions:
        result = ask_question(item["question"], 1)
        answer = result["answer"].lower()
        if "any_keywords" in item:
            passed = any(k.lower() in answer for k in item["any_keywords"])
        else:
            keywords = [k.lower() for k in item["expected_keywords"]]
            passed = all(k in answer for k in keywords)
        if passed:
            grounded += 1
        total_latency += result["latency_ms"]
        total_tokens += result["total_tokens"]
        results.append({
            "id": item["id"],
            "question": item["question"],
            "answer": result["answer"],
            "passed": passed,
            "latency_ms": result["latency_ms"],
            "total_tokens": result["total_tokens"],
        })
        print(str(item["id"]) + ". " + ("PASS" if passed else "FAIL") + " - " + str(result["latency_ms"]) + "ms - " + item["question"])
    total = len(questions)
    print("")
    print("Total: " + str(total))
    print("Grounded: " + str(grounded) + "/" + str(total) + " = " + str(round(grounded / total * 100, 1)) + "%")
    print("Avg latency: " + str(round(total_latency / total, 1)) + "ms")
    print("Total tokens: " + str(total_tokens))
    output_path = Path(__file__).parent / "results.json"
    output_path.write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()