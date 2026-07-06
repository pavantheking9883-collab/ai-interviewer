"""Unit tests for Score value object"""
import pytest
from app.domain.value_objects.score import Score, ScoreCategory


class TestScoreValidation:
    """Test score validation."""
    
    def test_valid_score(self):
        """Should accept valid score."""
        score = Score(85.5)
        assert score.value == 85.5
    
    def test_zero_score(self):
        """Should accept zero."""
        score = Score(0)
        assert score.value == 0
    
    def test_max_score(self):
        """Should accept max value."""
        score = Score(100)
        assert score.value == 100
    
    def test_negative_score_raises_error(self):
        """Should reject negative score."""
        with pytest.raises(ValueError, match="Score cannot be negative"):
            Score(-1)
    
    def test_score_exceeds_max_raises_error(self):
        """Should reject score > max."""
        with pytest.raises(ValueError, match="exceeds maximum"):
            Score(150)


class TestScoreProperties:
    """Test score properties."""
    
    def test_percentage(self):
        """Should calculate percentage."""
        score = Score(85.5)
        assert score.percentage == "85.50%"
    
    def test_normalized(self):
        """Should return normalized value."""
        score = Score(75)
        assert score.normalized == 0.75
    
    def test_grade_a(self):
        """Should return grade A for 90+."""
        assert Score(95).grade == "A"
        assert Score(90).grade == "A"
    
    def test_grade_b(self):
        """Should return grade B for 80-89."""
        assert Score(85).grade == "B"
        assert Score(80).grade == "B"
    
    def test_grade_f(self):
        """Should return grade F for <60."""
        assert Score(50).grade == "F"


class TestScoreComparison:
    """Test score comparison."""
    
    def test_less_than(self):
        """Should compare scores."""
        assert Score(70) < Score(80)
        assert not Score(80) < Score(70)
    
    def test_greater_than(self):
        """Should compare scores."""
        assert Score(80) > Score(70)
        assert not Score(70) > Score(80)
    
    def test_equal(self):
        """Should compare equal scores."""
        assert Score(75) == Score(75)


class TestScoreWithCategory:
    """Test score with category."""
    
    def test_score_with_category(self):
        """Should accept category."""
        score = Score(85, ScoreCategory.TECHNICAL_ACCURACY)
        assert score.category == ScoreCategory.TECHNICAL_ACCURACY
    
    def test_from_percentage(self):
        """Should create from percentage."""
        score = Score.from_percentage(75)
        assert score.value == 75
        assert score.percentage == "75.00%"
