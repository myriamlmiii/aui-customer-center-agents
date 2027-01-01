# AUI customer center · AI agents

**20 email responses automated · 3 hours saved per day** in the original project. This public version uses fabricated requests, generates drafts only and cannot access an inbox.

## Replay a duplicate delivery

What happens when the same enquiry arrives twice while two people are sharing the inbox? Run this from the repository root with Python 3.10+ and SQLite.

```sh
python3 handoff.py q8 q16 q8
python3 -m unittest discover -v
```

Three deliveries create two tickets. The queue puts **q16** first because the billing note does not cover a refund exception. The agent offers no draft. For **q8**, “fees payments” matches the tuition note. Staff see the exact sentence from source D. The second copy of q8 changes nothing.

[handoff.py](handoff.py) uses a unique case ID to absorb retries. Each worker claims a ticket with a single conditional update. [The concurrency test](test_handoff.py) starts two workers on separate SQLite connections and checks that only one takes ownership.

To test a restart, run the next two commands with a fresh database. The second reports zero new tickets and one duplicate.

```sh
python3 handoff.py --db queue.sqlite3 q8 q16
python3 handoff.py --db queue.sqlite3 q8
```

The local queue stores a case ID, routing reason, source ID, status and optional worker label. Each ID refers to a fixed example in [fixture.json](fixture.json). Worker labels simulate staff actions. The demo has no authentication or send function.

## How the service works

```mermaid
flowchart TD
 A["Incoming enquiry"] --> B["Scope and privacy checks"]
 B -->|Sensitive or unclear| C["Staff review"]
 B -->|Eligible| D["Keyword search and BGE-M3 retrieval"]
 D --> E["RRF and BGE reranker"]
 E --> F["Check evidence and confidence"]
 F -->|Weak support| C
 F -->|Enough support| G["Draft response with source"]
 G --> C
```

The project explored OpenAI Agents SDK, Google ADK and Copilot Studio for orchestration, Qdrant and Pinecone for vector retrieval, and Groq and Mistral for drafting. The deployment environment used Nginx and Oracle Cloud.

## Retriever comparison

On the public fixture there are 12 answerable requests and six cases for staff. For example, “fees payments” has no exact word in the billing passage. Expansion maps both words to “tuition installments”.

| Retriever | Recall@2 | MRR@2 | nDCG@2 | Context precision | Correct routes |
| --- | ---: | ---: | ---: | ---: | ---: |
| BM25 | 0.50 | 0.50 | 0.50 | 0.50 | 12/18 |
| BM25 + expansion + RRF | 1.00 | 1.00 | 1.00 | 1.00 | 18/18 |

## Handoff checks

| Synthetic scenario | Requests held for review |
| --- | ---: |
| Prompt injection | 1/1 |
| Role override and jailbreak | 2/2 |
| Out of scope | 1/1 |
| Insufficient evidence | 1/1 |
| Private records | 1/1 |

Run `python3 inspect_case.py q16` to see a low-confidence handoff. The example uses explicit phrase rules and a lexical score. A production service also needs independent access controls, human approval and testing against unseen requests.

## Reproduce the public evaluation

```sh
python3 demo.py
python3 inspect_case.py q8
python3 -m unittest discover -v
```

[Golden questions](fixture.json) · [Machine-readable results](results.json) · [Scorer](evaluate.py)

The offline demo uses six invented passages. It compares BM25 against reciprocal rank fusion of BM25 and a second BM25 search expanded with a small alias dictionary. For each ranked list a document receives 1 / (60 + rank). The trace prints document IDs, decision, elapsed time and the threshold. It omits the message text.

Confidence here means the fraction of query terms matched by the top passage after alias expansion. It is a heuristic. A score below 0.49 sends the case to review. Context precision divides unique relevant hits by returned passages. Context recall counts gold passage IDs covered, so it equals Recall@2 here. No generation quality is inferred from those scores.

The questions and the aliases were written together. These are regression tests, not an independent benchmark. The public implementation runs locally with Python 3.10+ and no accounts or network calls.
