"""Task-generation strategies. Each strategy yields Candidate objects; the
validator decides which become tasks."""

from .bug_injection import BugInjection
from .feature_removal import FeatureRemoval
from .llm_feature import LLMFeature

STRATEGIES = {
    "feature_removal": FeatureRemoval,
    "bug_injection": BugInjection,
    "llm_feature": LLMFeature,
}
