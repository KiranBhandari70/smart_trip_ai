from transformers import pipeline

class ItineraryGenerator:
    def __init__(self):
        """
        J-1: Hugging Face Transformers (LLM-based NLG)
        Uses a lightweight model like T5 or BART to format output.
        """
        self.summarizer = pipeline("summarization", model="facebook/bart-large-cnn")

    def generate_narrative(self, structured_plan):
        """
        Takes the output of Genetic Algorithm and turns it into readable text
        """
        # For small-scale local deployment, we can use template-based formatting
        # or a fine-tuned small LLM.
        return f"A beautiful journey through {structured_plan['destination']}."
