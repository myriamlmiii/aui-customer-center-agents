# AUI customer center · AI agents

**20 email responses automated · 3 hours saved per day** in the original project. This public version uses fabricated requests, generates drafts only and cannot access an inbox.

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
