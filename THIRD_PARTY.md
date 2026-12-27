# Third-party components

The release contains the installer and Research Discovery source. The installer obtains the following components separately.

- [Microsoft ResearchStudio-Idea](https://github.com/microsoft/ResearchStudio/tree/e1aa159942687f5828b935eace36c02fb64ad7f3/ResearchStudio-Idea), [MIT](https://github.com/microsoft/ResearchStudio/blob/e1aa159942687f5828b935eace36c02fb64ad7f3/LICENSE). Each installed Microsoft skill receives a copy of the original license. The installer adapts paths and shell instructions in SKILL.md and preserves upstream Python code.
- [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41), [model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), Apache-2.0. The installer fetches the tokenizer and quantized ONNX model for local inference.
- Python dependencies are listed in [requirements.txt](requirements.txt) and installed into a virtual environment. Their respective licenses apply. In particular, review [PyMuPDF licensing](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright) before distributing a combined environment.
- Search providers and publishers set their own access and reuse terms. The release includes no benchmark corpus, manuscripts, reviews, model weights or third-party runtime distributions.
