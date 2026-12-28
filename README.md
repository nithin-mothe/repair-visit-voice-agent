# Repair visit voice agent

An agent system that calls repair customers, confirms tomorrow's visit, collects the details in Hindi or English, and plans the technicians' day. Text simulation, mock data only.

**The main idea:** the language model only reads what the customer said. Plain code makes every decision, and PostgreSQL has the last word on who gets which place.

![Flow diagram](docs/flow_diagram.png)

| What to look at | Where |
|---|---|
| Demo video, 3 minutes | [docs/demo.mp4](docs/demo.mp4) |
| Results for the 8 test cases, with transcripts | [docs/test_results.md](docs/test_results.md) |
| Integration design, one page | [docs/integration_design.pdf](docs/integration_design.pdf) |
| 10 fine-tuning samples | [data/training_samples.jsonl](data/training_samples.jsonl) |
| FAQ and price list used by RAG | [data/faq.md](data/faq.md) |
| Table schema and schedule query | [db/schema.sql](db/schema.sql), [db/tomorrow.sql](db/tomorrow.sql) |

## Setup

You need Python 3.11 or newer, Docker, and [Ollama](https://ollama.com). No paid key is needed. On Windows, `windows_setup.bat` does all the steps below.

```bash
ollama pull gemma3:4b
ollama pull embeddinggemma

docker compose up -d                # PostgreSQL and MongoDB

python -m venv .venv
.venv\Scripts\activate              # Windows. On Linux or Mac: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env              # Windows. On Linux or Mac: cp .env.example .env

python setup_db.py                  # tables and mock data
```

## Run it

| Command | What it does |
|---|---|
| `python talk.py 3` | You play customer 3. Type a key or a sentence. Enter alone means no answer |
| `python run_day.py` | Calls all customers with scripted replies, then prints the final schedule |
| `python run_tests.py` | Runs the 8 cases and extra checks, writes `docs/test_results.md` |
| `python show_data.py` | Schedule by technician, one MongoDB document, and the cases sent to a human |
| `python make_traces.py` | Makes one good and one failed LangSmith trace. Needs your key in `.env` |

## How the pieces are used

| File | Job |
|---|---|
| `app/graph.py` | LangGraph: five nodes and the routes between them |
| `app/agents.py` | The nodes: calling, detail, FAQ, decision, human handoff. `decide()` holds all the rules |
| `app/llm.py` | LangChain: prompt, model call and structured output into `CustomerReply` |
| `app/rag.py` | RAG over `data/faq.md`. Any number that is not in the FAQ text is rejected |
| `app/safety.py` | Danger and "do not call" words, checked without the model |
| `app/db.py`, `app/logs.py` | PostgreSQL and MongoDB |
| `app/call.py` | Runs one call and traces it in LangSmith as one run |

**State and pausing.** Each time the agent speaks, the graph stops with `interrupt()` and waits. The simulation resumes it with the customer's reply. With a real phone line, the provider's webhook would do the same.

**Human handoff.** Urgent, unclear, unanswered and failed calls end in the `human_handoff` node, which opens a ticket. Urgent tickets come first.

## Why two databases

**PostgreSQL** holds customers, visits, technicians, the schedule, the waiting list and call responses. These facts are linked, and they must never disagree. Moving a visit or filling a place has to happen completely or not at all, which is what transactions give us.

**MongoDB** holds transcripts, extracted JSON and decision logs. Each call has a different length and different fields, we write it once and read it as a whole, and nothing else depends on its shape.

### The same technician cannot be booked twice

`schedule` has the primary key `(technician_id, visit_date, slot)`. If two calls want the same place at the same moment, PostgreSQL accepts one and refuses the other, and the code tries the next technician. `run_tests.py` checks this with two threads racing for the last place.

## Rules I chose

- Silence never cancels a visit. After two unanswered calls the place is kept and a human follows up.
- "I will not be home" beats an earlier press of 1. If no new time is given, the place goes to the waiting list.
- A vague time is never guessed. The agent offers the free slots, and a human takes over after four turns.
- "Do not call me again" is saved at once. The visit is kept, and a human settles it without phoning.
- A person placed from the waiting list is called too, so the technician does not reach a locked home.

## Limits

- Text only. Speech to text would plug in where `get_reply` is called in `app/call.py`.
- The schedule covers tomorrow. A customer who wants another day goes to a human.
- Technicians are treated as able to repair every appliance.
- `gemma3:4b` is small and can misread a sentence. That is why danger words, prices and bookings are checked by code as well.
- Paused calls are kept in memory. A live system would use LangGraph's PostgreSQL checkpointer.

I used AI coding tools for this assignment.
