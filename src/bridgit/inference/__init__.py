"""What is known about hands. Depends only on the model."""

from .evaluator import evaluate
from .hand_summary import HandSummary, SuitQuality, SuitSummary
from .ranges import CombineRule, combine_range, combine_set, combine_value
