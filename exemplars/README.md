# M2 few-shot exemplars

`prompts.md`'s M2 template opens with "Here are 3 examples of completed
Patra model cards to learn the format and style" -- these three exemplars
were never archived alongside the prompt templates. The three `.md` files
in this directory are **hand-written reconstructions**, not the exemplars
the published run actually used: they exist so `llm/methods.py:run_m2` has
something concrete to prepend to the M2 prompt, in the style the prompt
template implies (a JSON Patra card, one field per line, terse
`reasoning`). See ../CODE.md.

`llm/methods.py:load_exemplars` concatenates every `*.md` file in this
directory in sorted order and substitutes the result for `{exemplars}`.
