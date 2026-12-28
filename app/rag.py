"""RAG: answer a customer question only from data/faq.md, or say we do not know."""
import re
from functools import lru_cache

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_ollama import OllamaEmbeddings

from app.config import EMBED_MODEL, ROOT
from app.llm import chat_model
from app.models import FaqAnswer

PROMPT = ChatPromptTemplate.from_messages([
    ("system", "Answer the customer using only the FAQ below, in one short sentence in {language}. "
               "First copy the FAQ sentence that states the answer into quote, word for word. "
               "If the FAQ does not state the answer, set found to false and leave the rest empty.\n\nFAQ:\n{faq}"),
    # Two examples: a price that is written down, and a repair whose price is not.
    ("human", "What does geyser descaling cost?"),
    ("ai", '{{"found": true, "quote": "Geyser descaling costs Rs 399.", "answer": "Geyser descaling costs Rs 399."}}'),
    ("human", "How much will you charge to repair my fan?"),
    ("ai", '{{"found": false, "quote": "", "answer": ""}}'),
    ("human", "{question}"),
])


@lru_cache
def vector_store() -> InMemoryVectorStore:
    """One chunk per FAQ heading. The file is short, so memory is enough."""
    sections = (ROOT / "data/faq.md").read_text(encoding="utf-8").split("\n## ")[1:]
    return InMemoryVectorStore.from_texts(sections, OllamaEmbeddings(model=EMBED_MODEL))


def answer_question(question: str, language: str) -> FaqAnswer:
    chunks = vector_store().as_retriever(search_kwargs={"k": 3}).invoke(question)
    faq = "\n\n".join(c.page_content for c in chunks)
    chain = PROMPT | chat_model().with_structured_output(FaqAnswer)
    result = chain.invoke({"faq": faq, "question": question,
                           "language": "Hindi" if language == "hi" else "English"},
                          {"run_name": "answer_from_faq"})
    # Guards in plain code, because a wrong price is worse than no answer.
    invented = set(re.findall(r"\d+", result.answer)) - set(re.findall(r"\d+", faq))
    asked = question.lower()
    asks_price = re.search(r"cost|price|charge|how much", asked)
    no_price = asks_price and not re.search(r"Rs|free", result.quote)
    only_visit_charge = asks_price and "visit charge" in result.quote and "visit" not in asked
    if (not result.answer or not result.quote or result.quote not in faq
            or invented or no_price or only_visit_charge):
        return FaqAnswer(found=False, quote="", answer="")
    return result
