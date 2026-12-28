"""LangChain: turn one customer sentence into a CustomerReply object."""
from functools import lru_cache

from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate

from app.config import CHAT_MODEL
from app.models import CustomerReply

SYSTEM = """You read what a customer said on a phone call about a home appliance repair visit tomorrow.
The customer speaks English, Hindi, or Hindi in English letters. Fill in the JSON. Use only the words after "Customer said". Never guess: use null when the customer did not say it.

intent:
- give_details: describes the problem, the landmark or a time tomorrow
- not_home: will not be at home for the booked visit
- cancel: no longer wants any visit
- other_day: names a different day or says "not tomorrow". A time such as "9 to 11" or "after lunch" still means tomorrow, so that is give_details
- stop_calling: does not want phone calls
- question: asks us something, such as a price, payment or warranty
- unclear: none of these, or you cannot tell
problem: the appliance fault, in short English. landmark: the place near the home, in English letters.
preferred_slot: only when the customer names a time inside one of these slots:
  09-11 is 9 to 11 AM, 11-13 is 11 AM to 1 PM, 14-16 is 2 to 4 PM, 16-18 is 4 to 6 PM.
time_is_vague: true for a loose time such as "after lunch", "evening" or "any time"; then preferred_slot is null.
question: the customer's question in English, or null.
is_urgent: true only for danger, such as fire, smoke, burning, sparks, electric shock or a gas leak."""

EXAMPLES = [
    ("human", "Agent asked: What is the problem with your mixer?\nCustomer said: mixer ka blade atak gaya hai, Lakshmi Talkies ke saamne, 2 baje ke baad aana"),
    ("ai", '{{"intent":"give_details","appliance":"mixer","problem":"blade is stuck","landmark":"opposite Lakshmi Talkies","preferred_slot":"14-16","time_is_vague":false,"question":null,"is_urgent":false}}'),
    ("human", "Agent asked: Which time suits you?\nCustomer said: any time in the evening is fine"),
    ("ai", '{{"intent":"give_details","appliance":null,"problem":null,"landmark":null,"preferred_slot":null,"time_is_vague":true,"question":null,"is_urgent":false}}'),
    ("human", "Agent asked: Sure, let us change it. Which time suits you tomorrow?\nCustomer said: 11 baje aa jao"),
    ("ai", '{{"intent":"give_details","appliance":null,"problem":null,"landmark":null,"preferred_slot":"11-13","time_is_vague":false,"question":null,"is_urgent":false}}'),
    ("human", "Agent asked: What is the problem with your TV?\nCustomer said: kya aap card lete ho?"),
    ("ai", '{{"intent":"question","appliance":null,"problem":null,"landmark":null,"preferred_slot":null,"time_is_vague":false,"question":"Do you accept cards?","is_urgent":false}}'),
]

PROMPT = ChatPromptTemplate.from_messages(
    [("system", SYSTEM), *EXAMPLES, ("human", "Agent asked: {asked}\nCustomer said: {said}")]
)


@lru_cache
def chat_model():
    return init_chat_model(CHAT_MODEL, temperature=0)


def understand(asked: str, said: str) -> CustomerReply:
    chain = PROMPT | chat_model().with_structured_output(CustomerReply)
    return chain.invoke({"asked": asked, "said": said}, {"run_name": "understand_reply"})
