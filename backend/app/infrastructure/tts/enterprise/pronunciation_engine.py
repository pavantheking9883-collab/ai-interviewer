"""
Pronunciation Dictionary Engine

Ensures correct pronunciation of technical terms using IPA phonemes.

Technical Terms Covered:
  - Programming: FastAPI, Kubernetes, PostgreSQL, Docker, Redis, PyTorch, TensorFlow
  - Frameworks: LangChain, OpenAI, Anthropic, Gemini
  - Concepts: MCP, GraphQL, MongoDB, TypeScript
"""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class PronunciationEngine:
    """
    Manages pronunciation dictionary for technical terms.
    """
    
    def __init__(self):
        """Initialize pronunciation engine."""
        self._dictionary = self._initialize_dictionary()
        logger.info(f"PronunciationEngine initialized with {len(self._dictionary)} terms")
    
    def _initialize_dictionary(self) -> dict[str, str]:
        """Initialize technical term dictionary with IPA phonemes."""
        return {
            # Programming frameworks
            "FastAPI": "fæst eɪ piː aɪ",
            "Kubernetes": "kuːbərˈneɪtɪz",
            "PostgreSQL": "poʊstɡrɛs kjuː ɛl",
            "Redis": "rɛdɪs",
            "Docker": "dɑːkər",
            "PyTorch": "paɪ tɔːrtʃ",
            "TensorFlow": "tɛnsər floʊ",
            "TypeScript": "taɪp skrɪpt",
            "GraphQL": "ɡræf kjuː ɛl",
            "MongoDB": "mɑːŋɡoʊ diː biː",
            
            # AI/ML
            "OpenAI": "oʊpən eɪ aɪ",
            "Anthropic": "ænˈθroʊpɪk",
            "Gemini": "ˈdʒɛmɪni",
            "LangChain": "læŋ tʃeɪn",
            "PyTorch": "paɪ tɔːrtʃ",
            "CUDA": "ˈkuːdə",
            "GPU": "dʒiː piː juː",
            "TPU": "tiː piː juː",
            
            # Cloud platforms
            "AWS": "eɪ dʌbəljuː ɛs",
            "GCP": "dʒiː siː piː",
            "Azure": "ˈæʒər",
            "Kubernetes": "kuːbərˈneɪtɪz",
            "Docker": "dɑːkər",
            
            # Protocols/Standards
            "HTTP": "eɪtʃ tiː tiː piː",
            "HTTPS": "eɪtʃ tiː tiː piː ɛs",
            "REST": "rɛst",
            "GraphQL": "ɡræf kjuː ɛl",
            "gRPC": "dʒiː ɑːr piː siː",
            "WebSocket": "wɛb ˈsɑːkɪt",
            
            # Databases
            "PostgreSQL": "poʊstɡrɛs kjuː ɛl",
            "MongoDB": "mɑːŋɡoʊ diː biː",
            "DynamoDB": "daɪˈnæmoʊ diː biː",
            "Cassandra": "kəˈsændrə",
            "Redis": "rɛdɪs",
            
            # Tools
            "Git": "ɡɪt",
            "GitHub": "ɡɪt ˈhʌb",
            "GitLab": "ɡɪt læb",
            "Docker": "dɑːkər",
            "Kubernetes": "kuːbərˈneɪtɪz",
            
            # Concepts
            "MCP": "ɛm siː piː",
            "API": "eɪ piː aɪ",
            "SDK": "ɛs diː keɪ",
            "CI/CD": "siː aɪ siː diː",
            "DevOps": "dɛv ɑːps",
            
            # Others
            "JavaScript": "ˈdʒɑːvə skrɪpt",
            "Python": "ˈpaɪθən",
            "JavaScript": "ˈdʒɑːvə skrɪpt",
            "TypeScript": "taɪp skrɪpt",
            "Kotlin": "ˈkoʊtlɪn",
            "Rust": "rʌst",
            "Go": "ɡoʊ",
        }
    
    def get_pronunciation(self, term: str) -> Optional[str]:
        """
        Get IPA pronunciation for term.
        
        Args:
            term: Technical term
        
        Returns:
            IPA phoneme string or None if not found
        """
        # Case-insensitive lookup
        for key, value in self._dictionary.items():
            if key.lower() == term.lower():
                return value
        
        return None
    
    def add_term(self, term: str, ipa_phoneme: str) -> None:
        """
        Add custom term to dictionary.
        
        Args:
            term: Technical term
            ipa_phoneme: IPA phoneme notation
        """
        self._dictionary[term] = ipa_phoneme
        logger.info(f"Added pronunciation: {term} → {ipa_phoneme}")
    
    def to_ssml_phoneme(self, term: str, ipa_phoneme: str) -> str:
        """
        Convert term and IPA to SSML phoneme tag.
        
        Args:
            term: Original term
            ipa_phoneme: IPA phoneme
        
        Returns:
            SSML phoneme tag
        """
        return f'<phoneme alphabet="ipa" ph="{ipa_phoneme}">{term}</phoneme>'
    
    def replace_in_text(self, text: str) -> str:
        """
        Replace all known terms in text with SSML phoneme tags.
        
        Args:
            text: Input text
        
        Returns:
            Text with SSML phoneme tags
        """
        result = text
        
        for term, ipa_phoneme in self._dictionary.items():
            # Case-insensitive replacement with word boundaries
            import re
            pattern = rf'\b{re.escape(term)}\b'
            ssml_tag = self.to_ssml_phoneme(term, ipa_phoneme)
            result = re.sub(pattern, ssml_tag, result, flags=re.IGNORECASE)
        
        return result
    
    def list_terms(self) -> list[str]:
        """List all known terms."""
        return list(self._dictionary.keys())
    
    def get_stats(self) -> dict:
        """Get dictionary statistics."""
        return {
            "total_terms": len(self._dictionary),
            "categories": {
                "frameworks": sum(1 for t in self._dictionary if any(
                    x in t.lower() for x in ['api', 'flow', 'script']
                )),
                "cloud": sum(1 for t in self._dictionary if any(
                    x in t.lower() for x in ['aws', 'gcp', 'azure', 'docker']
                )),
                "databases": sum(1 for t in self._dictionary if any(
                    x in t.lower() for x in ['sql', 'mongo', 'dynamo', 'cassandra']
                )),
            },
        }


# Global engine singleton
_pronunciation_engine: Optional[PronunciationEngine] = None


def get_pronunciation_engine() -> PronunciationEngine:
    """Get global pronunciation engine singleton."""
    global _pronunciation_engine
    if _pronunciation_engine is None:
        _pronunciation_engine = PronunciationEngine()
    return _pronunciation_engine
