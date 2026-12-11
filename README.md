# Tool-use demo

A small Python script where an AI model (Gemini) calls one function, `get_price`, to look up a menu price in a local file (`prices.json`). It shows the tool-use loop one step at a time. Standard library only, no packages to install.

Built with AI assistance (Claude). I ran it against the real Gemini API and I can explain each step below.

## Run it

1. Get a free API key from [Google AI Studio](https://aistudio.google.com/apikey).
2. Set it as an environment variable (never put it in the code):
   - Windows PowerShell: `$env:GEMINI_API_KEY="your-key"`
   - macOS / Linux: `export GEMINI_API_KEY="your-key"`
3. Ask a question:

```
python tool_use_demo.py "How much is the iced latte?"
```

The script prints each time the model asks for the function and what my code returned, then the final answer.

Tests (no API key needed, the model is replaced by a fake): `python -m unittest`

## The tool-use loop

The key idea: **the model never runs the function.** It only asks for it. My code runs it and hands back the result.

1. **I send the question and describe the function.** The request holds the user's question and `TOOLS`: the function's name, what it does and its arguments. The model sees this description, not the Python code.
2. **The model decides.** It either answers directly or replies with a `functionCall`, for example `get_price(product="iced latte")`. For a price question it asks for the function, because it cannot know the price on its own.
3. **My code runs the function.** `run()` looks the name up in `FUNCTIONS` and calls the real `get_price`, which reads `prices.json`. If the model asks for a name I did not define, it gets an error back instead of crashing the script.
4. **I send the result back.** The result goes back as a `functionResponse` message, together with the conversation so far, including the model's own request.
5. **The model writes the final answer.** With the price in hand it replies in plain language. A reply with no function request ends the loop. If the model asks for the function again, steps 3 and 4 repeat, up to `MAX_ROUNDS` (5) so it cannot loop forever.

If the product is not on the menu, `get_price` returns an error message and the model tells the user instead of inventing a price. The tests check this, and they check that the loop stops after 5 rounds.

## Files

- `tool_use_demo.py`: the script and the loop (`run`)
- `prices.json`: the local file the function reads
- `test_tool_use_demo.py`: tests with a fake model

## Limits

- It has one function and one data file. A real system would add more functions and check the arguments before running them.
- It uses Gemini's free tier, so it can fail with a quota error (HTTP 429) when the free limit is reached. The script prints the error and stops.

## License

MIT. See `LICENSE`.
