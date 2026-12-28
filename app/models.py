"""The JSON shapes the language model must fill in."""
from typing import Literal, Optional

from pydantic import BaseModel

Slot = Literal["09-11", "11-13", "14-16", "16-18"]


class CustomerReply(BaseModel):
    """What one customer sentence means. The JSONL samples use this same shape."""
    intent: Literal["give_details", "not_home", "cancel", "other_day",
                    "stop_calling", "question", "unclear"]
    appliance: Optional[str] = None
    problem: Optional[str] = None
    landmark: Optional[str] = None
    preferred_slot: Optional[Slot] = None
    time_is_vague: bool = False
    question: Optional[str] = None
    is_urgent: bool = False


class FaqAnswer(BaseModel):
    """The answer to a customer question with the FAQ sentence behind it, or found=False."""
    found: bool
    quote: str
    answer: str
