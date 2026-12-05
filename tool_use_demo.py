"""A model that calls one function: get_price, which looks a product up in prices.json.

Usage:  set GEMINI_API_KEY, then  python tool_use_demo.py "How much is the iced latte?"
Standard library only, so every step of the tool-use loop is visible below.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

MODEL = "gemini-3.5-flash"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
PRICES = Path(__file__).with_name("prices.json")
MAX_ROUNDS = 5  # safety stop: the model may not ask for tools forever

# STEP 1 material: the description of the function the model is allowed to ask for.
# The model never sees the Python code, only this name, description and argument list.
TOOLS = [{
    "functionDeclarations": [{
        "name": "get_price",
        "description": "Look up the price in pesos of one product on the menu.",
        "parameters": {
            "type": "object",
            "properties": {"product": {"type": "string", "description": "Product name, e.g. 'iced latte'"}},
            "required": ["product"],
        },
    }]
}]


def get_price(product: str) -> dict:
    """The real function. It runs on my computer, never inside the model."""
    prices = json.loads(PRICES.read_text(encoding="utf-8"))
    key = product.strip().lower()
    if key in prices:
        return {"product": key, "price_php": prices[key]}
    return {"error": f"No product named '{product}' on the menu."}


FUNCTIONS = {"get_price": get_price}  # name the model may ask for -> function I will run


def call_gemini(contents: list) -> dict:
    """Send the conversation so far to Gemini and return the model's reply message."""
    body = json.dumps({"contents": contents, "tools": TOOLS}).encode()
    request = urllib.request.Request(
        URL, data=body, headers={"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]}
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)["candidates"][0]["content"]
    except urllib.error.HTTPError as error:
        sys.exit(f"Gemini returned HTTP {error.code}: {error.read().decode()[:300]}")


def run(question: str, call_model=call_gemini) -> str:
    contents = [{"role": "user", "parts": [{"text": question}]}]  # STEP 1: the question goes in

    for _ in range(MAX_ROUNDS):
        reply = call_model(contents)  # STEP 2: the model answers, or asks for a function
        contents.append(reply)  # keep its reply exactly as sent; the next call needs it
        calls = [p["functionCall"] for p in reply.get("parts", []) if "functionCall" in p]

        if not calls:  # STEP 5: no more requests, so this text is the final answer
            return "".join(p.get("text", "") for p in reply.get("parts", [])).strip()

        results = []
        for call in calls:
            print(f"  model asked for {call['name']}({call.get('args', {})})")
            function = FUNCTIONS.get(call["name"])
            # STEP 3: my code runs the function. Unknown names get an error, not a crash.
            output = function(**call.get("args", {})) if function else {"error": f"Unknown function {call['name']}"}
            print(f"  my code returned {output}")
            results.append({"functionResponse": {"name": call["name"], "response": output}})
        contents.append({"role": "user", "parts": results})  # STEP 4: the results go back to the model

    return "Stopped: the model kept asking for functions."


if __name__ == "__main__":
    print(run(" ".join(sys.argv[1:]) or "How much is the iced latte?"))
