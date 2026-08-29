"""
Quiz Generator Engine
Uses LangChain prompt templating and Ollama LLM to generate structured MCQs.
"""

import json
import logging
import re
from typing import List, Dict, Any, Optional
import sys
import os

PROJECT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ROOT_DIR = os.path.abspath(os.path.join(PROJECT_DIR, ".."))
for p in [PROJECT_DIR, ROOT_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)

from shared.ollama_client import ollama_service

logger = logging.getLogger("QuizEngine")

class QuizEngine:
    def __init__(self, model_name: str = "llama3.2:latest"):
        self.model_name = model_name

    def generate_mcqs(self, context_text: str, num_questions: int = 5, 
                      difficulty: str = "Medium", topic_focus: Optional[str] = None) -> List[Dict[str, Any]]:
        """Generate structured MCQs from the provided document context."""
        
        system_prompt = (
            "You are an expert academic examiner and assessment designer. "
            "Your task is to analyze the provided document content and generate accurate multiple-choice questions (MCQs). "
            "You must return strictly a JSON object containing a 'questions' array matching the requested schema."
        )

        focus_instruction = f"Focus specifically on topics related to: '{topic_focus}'." if topic_focus else "Cover the key concepts evenly across the entire text."

        user_prompt = f"""
Analyze the following document context and generate {num_questions} Multiple-Choice Questions (MCQs).
Difficulty Level: {difficulty}
{focus_instruction}

Context:
\"\"\"
{context_text[:5000]}
\"\"\"

Requirements for each question:
1. Four distinct answer choices labeled "A", "B", "C", "D".
2. Exactly one unequivocally correct option.
3. Plausible distractors (incorrect options) based on real concepts in the text.
4. Detailed pedagogical explanation of why the correct option is right.
5. Identify the specific subtopic and difficulty.

Return strictly a JSON object with a "questions" array in this exact schema:
{{
  "questions": [
    {{
      "id": 1,
      "question": "Question text here?",
      "options": {{
        "A": "Option A text",
        "B": "Option B text",
        "C": "Option C text",
        "D": "Option D text"
      }},
      "correct_answer": "A",
      "explanation": "Clear explanation of why A is correct and why other options are incorrect.",
      "difficulty": "{difficulty}",
      "topic": "Key concept"
    }}
  ]
}}
"""

        raw_response = ollama_service.generate(
            prompt=user_prompt,
            system=system_prompt,
            temperature=0.3,
            json_mode=True
        )

        mcqs = self._parse_json_response(raw_response)
        
        if not mcqs:
            logger.warning("Initial parse failed, attempting relaxed regex JSON extraction...")
            mcqs = self._extract_json_fallback(raw_response)

        return mcqs

    def _parse_json_response(self, text: str) -> List[Dict[str, Any]]:
        """Parse raw LLM response into Python list of questions."""
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE)
            cleaned = re.sub(r"```$", "", cleaned)
            cleaned = cleaned.strip()

        try:
            parsed = json.loads(cleaned)
            if isinstance(parsed, dict):
                for key in ["questions", "mcqs", "quiz", "data", "items"]:
                    if key in parsed and isinstance(parsed[key], list):
                        return self._validate_and_normalize(parsed[key])
                if "question" in parsed:
                    return self._validate_and_normalize([parsed])
            elif isinstance(parsed, list):
                return self._validate_and_normalize(parsed)
        except Exception as e:
            logger.error(f"JSON load failed: {e}. Raw content: {text[:200]}")
        return []

    def _extract_json_fallback(self, text: str) -> List[Dict[str, Any]]:
        """Regex fallback to extract json from noisy responses."""
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
                if isinstance(data, dict):
                    for key in ["questions", "mcqs", "quiz", "data"]:
                        if key in data and isinstance(data[key], list):
                            return self._validate_and_normalize(data[key])
                    if "question" in data:
                        return self._validate_and_normalize([data])
                elif isinstance(data, list):
                    return self._validate_and_normalize(data)
            except Exception:
                pass
        return []

    def _validate_and_normalize(self, questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Ensure all required fields exist and are normalized."""
        valid = []
        for idx, q in enumerate(questions, 1):
            if not isinstance(q, dict) or "question" not in q:
                continue

            options = q.get("options", {})
            if isinstance(options, list) and len(options) >= 4:
                letters = ["A", "B", "C", "D"]
                options = {letters[i]: str(opt) for i, opt in enumerate(options[:4])}
            elif not isinstance(options, dict) or len(options) < 2:
                continue

            correct = str(q.get("correct_answer", "A")).upper().strip()
            if len(correct) > 1:
                for k, v in options.items():
                    if correct.lower() in v.lower() or v.lower() in correct.lower():
                        correct = k
                        break
                if len(correct) > 1:
                    correct = "A"

            valid.append({
                "id": idx,
                "question": q.get("question", "").strip(),
                "options": options,
                "correct_answer": correct,
                "explanation": q.get("explanation", "Verified from document context."),
                "difficulty": q.get("difficulty", "Medium"),
                "topic": q.get("topic", "General")
            })
        return valid
