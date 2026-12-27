# Third-party notices

retriever adapts ideas and prompt rules from the open-source projects below. No source
files were copied; the adapted parts were rewritten and changed for this project. The
original licences are reproduced or referenced as their terms require.

## langchain-ai/open_deep_research (MIT)

https://github.com/langchain-ai/open_deep_research

Adapted in `retriever/prompts.py` (planner, reviewer and writer prompts): asking for
clarification only when needed; a bias towards a single unit of research; one sub-question
per compared item; standalone sub-questions without acronyms; stopping once the question can
be answered confidently; answering in the user's language.

```
MIT License

Copyright (c) 2025 LangChain

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## stanford-oval/storm (MIT)

https://github.com/stanford-oval/storm

Adapted in `retriever/prompts.py` and `retriever/render.py`: inline numbered citations on
every factual statement.

```
MIT License

Copyright (c) 2024 Stanford Open Virtual Assistant Lab

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## assafelovic/gpt-researcher (Apache License 2.0)

https://github.com/assafelovic/gpt-researcher

Adapted in `retriever/planner.py` and `retriever/prompts.py`: grounding the research plan
in a first scouting search, and writing plain-language search queries without search
operators. Modified: the scouting search feeds a single planning call that decides the
number and dependencies of sub-questions, instead of generating queries directly.

The project is licensed under the Apache License, Version 2.0. You may obtain a copy of the
licence at http://www.apache.org/licenses/LICENSE-2.0. The project ships no NOTICE file.

## Optional dependencies (installed separately, not distributed with retriever)

| Package | Licence | Used for |
|---|---|---|
| [MiniCheck](https://github.com/Liyan06/MiniCheck) | Apache-2.0 | `pip install "retriever[verify]"`: checks that a quote supports its claim |
| [sentence-transformers](https://github.com/UKPLab/sentence-transformers) | Apache-2.0 | `pip install "retriever[rerank]"`: cross-encoder passage reranking |
| [RapidOCR](https://github.com/RapidAI/RapidOCR) | Apache-2.0 (models from PaddleOCR, Apache-2.0) | `pip install "retriever[ocr]"`: scanned PDF pages and pictures in your files |
| [MarkItDown](https://github.com/microsoft/markitdown) | MIT | `pip install "retriever[formats]"`: PowerPoint, Excel and EPUB files in your folders |
| [textstat](https://github.com/textstat/textstat) | MIT | `pip install "retriever[evals]"`: readability scores in evals |

How retriever learns what a model accepts (`retriever/llm.py`) follows two projects: telling a refused option
from a refused value, and giving a format up only at the second failure, from
[bilingual_book_maker](https://github.com/yihong0618/bilingual_book_maker) (MIT, Copyright (c) 2023 yihong); reading a
schema's size limits from the refusal, and checking again when the server's version changes, from
[Hercules](https://github.com/test-zeus-ai/testzeus-hercules) (Apache-2.0, TestZeus). The code was rewritten for retriever.

Core dependencies (trafilatura, pypdfium2, bm25s, PyStemmer, rapidfuzz, ddgs, httpx,
openai, pydantic, rich, simpleeval, pint, model2vec, numpy, onnxruntime (MIT), tokenizers,
huggingface-hub) are installed from PyPI under their own permissive licences.

The answer check's model is [HHEM-2.1-Open](https://huggingface.co/vectara/hallucination_evaluation_model)
by Vectara (Apache-2.0), exported to ONNX (fp16) from upstream revision `de9a5e6b`. It is not shipped
with the package: it is downloaded on first use from [pranjal278/hhem-2.1-open-onnx](https://huggingface.co/pranjal278/hhem-2.1-open-onnx),
which holds the export, its licence and the script that made it. Its tokenizer is the [FLAN-T5-base](https://huggingface.co/google/flan-t5-base)
tokenizer by Google (Apache-2.0), downloaded from Hugging Face on first use. The answer-check
measurement uses the RAGTruth test set ([wandb/RAGTruth-processed](https://huggingface.co/datasets/wandb/RAGTruth-processed), MIT).
The framework mode's reader, [deepset/roberta-base-squad2](https://huggingface.co/deepset/roberta-base-squad2)
(CC-BY-4.0, by deepset), is downloaded on first use in the ONNX conversion
[onnx-community/roberta-base-squad2-ONNX](https://huggingface.co/onnx-community/roberta-base-squad2-ONNX),
not shipped. `evals/reader_squad.py` downloads the SQuAD 2.0 dev set (CC-BY-SA-4.0) to score readers.

The search model [minishlab/potion-base-8M](https://huggingface.co/minishlab/potion-base-8M)
(MIT) is downloaded from Hugging Face on first use, not shipped.

PyMuPDF / pymupdf4llm are deliberately not used because they are AGPL-licensed.
