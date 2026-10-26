"""Optional local Hugging Face text generation adapter (loaded on demand)."""

import os


class HuggingFaceGenerator:
    def __init__(self, model_name=None, max_new_tokens=400, pipeline_factory=None):
        self.model_name = model_name or os.getenv("SMARTTRIP_NLG_MODEL")
        self.max_new_tokens = int(max_new_tokens)
        self._pipeline_factory = pipeline_factory
        self._generator = None
        if self.max_new_tokens < 1:
            raise ValueError("max_new_tokens must be positive.")

    def _load(self):
        if self._generator is None:
            factory = self._pipeline_factory
            if factory is None:
                try:
                    from transformers import pipeline
                except ImportError as exc:
                    raise RuntimeError("Install transformers and configure SMARTTRIP_NLG_MODEL to enable local generation.") from exc
                factory = pipeline
            if not self.model_name:
                raise RuntimeError("SMARTTRIP_NLG_MODEL is required to enable local generation.")
            self._generator = factory("text-generation", model=self.model_name)
        return self._generator

    def generate(self, prompt):
        result = self._load()(str(prompt), max_new_tokens=self.max_new_tokens, do_sample=False)
        if not result or not isinstance(result[0], dict):
            raise RuntimeError("The text generation model returned no text.")
        text = result[0].get("generated_text")
        if not isinstance(text, str) or not text.strip():
            raise RuntimeError("The text generation model returned no text.")
        return text.strip()
