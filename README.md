# Campus Assistant

Ask a university curriculum a question in plain English and get a short answer with the page it came from. The AI model runs on your own laptop. After the first setup it needs no internet, no API key and no cloud service.

It answers questions about the [AICTE Model Curriculum for B.Tech AI and Data Science, 2021](https://aicte.gov.in/sites/default/files/CS%20(AIDS).pdf) (157 pages), the edition AICTE's website still lists for this degree.

**It got 17 of 25 test questions right (68%), up from 9 (36%) in the first version.** On 15 extra questions kept away from all tuning it got 8 right (53%, up from 33%), so expect about 6 in 10. Across all 40 it made something up 9 times, so always check the page it shows. It is strong on simple lookups and weak on tables and sums. An answer takes about 7 seconds on an Apple M1 laptop with 8 GB of memory, and uses 2.9 GB of it.

![The assistant answering a question, with the page it used](docs/screenshot.png)

## Run it

You need about 4 GB of free disk space and a laptop with 8 GB of memory. Most of the setup is one 2.1 GB model download; everything else took about 2 minutes on a clean copy. At 50 Mbps or faster, that is under 10 minutes in all.

1. Install [Ollama](https://ollama.com/download), which runs the model, and open it.
2. Install [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs the right Python and packages for you.
3. Run:

   ```bash
   git clone https://github.com/mdfaheem23/ondevice-campus-assistant.git
   cd ondevice-campus-assistant
   uv run campus
   ```

The model downloads by itself the first time, then the page opens at http://127.0.0.1:8000. To see that it really is on your laptop, turn off Wi-Fi and ask something else.

## How to use it

1. **Ask in your own words**, or click one of the examples on the page. For instance:
   - "In which semester is Machine Learning taught?"
   - "What marks does a student need to pass a theory course?"
   - "Which elective teaches n-grams and word vectors?"
2. **Check the page.** Under each answer is the passage it came from, with its page number. **Open page** shows that page of the PDF.
3. **If it isn't in the document, it should say so.** Try "How much is the tuition fee?". It then lists the closest pages, so you can look for yourself.

Ask one thing at a time, and name the course or semester if you can. Each question is answered on its own, so "and what about its credits?" won't work. Press Esc to stop an answer.

| Command | What it does |
|---|---|
| `uv run campus` | Opens the assistant in your browser |
| `uv run campus --ask "your question"` | Answers once in the terminal, with the pages |
| `uv run campus --port 8001` | Uses another port |
| `uv run campus --preset baseline` | Runs the first version, to compare it with the improved one |

If something goes wrong:

| What you see | What to do |
|---|---|
| "Ollama is not answering" | Open the Ollama app, or run `ollama serve` in another terminal. |
| "Port 8000 is already in use" | `uv run campus --port 8001` |
| Answers are very slow | Close other big programs. The model needs about 3 GB of free memory. |

## How it works

```
Question ─► find 3 passages ─► Granite 4.1 3B writes the answer ─► answer + the pages used
            meaning (bge-small)   on this laptop, through Ollama
            + exact words (BM25)
```

| Part | Choice | Why |
|---|---|---|
| Language model | IBM Granite 4.1 3B, 4-bit | 3.4 billion parameters, so it is under the 4 billion limit (Qwen3-4B has 4.02 billion and is not). Apache 2.0 licence. |
| Search | `bge-small` + BM25 in Qdrant, inside the app | Meaning finds "how long is induction"; exact words find "PC203". |
| Reading the PDF | Docling, once, in advance | It keeps the credit tables as tables. The result is in `data/chunks/`, so you don't need Docling. |
| Page | FastAPI and plain HTML | No build step, and the page blocks itself from loading anything from another computer. |

It is based on Business RAG, my earlier project that answers staff questions with a cloud model. I kept its document reading, search and evaluation approach. I removed everything that needed the cloud or a server: Groq, Postgres, Redis and the agent.

## How good is it?

The test has 25 questions: 10 easy, 10 hard, and 5 whose answer is not in the document. They were written and checked against the PDF before the model saw any of them. Three setups were tested, each changing **one** thing from the one before.

| | 1. Baseline | 2. Course names added | 3. Model's own format (final) |
|---|---|---|---|
| **Right, all 25** | 9 (36%) | 11 (44%) | **17 (68%)** |
| Easy, of 10 | 4 | 6 | 8 |
| Hard, of 10 | 1 | 1 | 5 |
| Not in the document, of 5 | 4 | 4 | 4 |
| **Made something up, of 25** | 7 (28%) | 6 (24%) | **4 (16%)** |
| Said "can't find it" when it was there, of 20 | 8 | 5 | 3 |
| Incomplete, of 20 | 1 | 3 | 1 |
| Cited a page that holds the answer | 10 of 12 | 12 of 15 | 16 of 17 |
| Average response time | 8.2 s | 5.8 s | 6.8 s |
| Peak memory | 2.8 GB | 2.9 GB | 2.9 GB |

Don't read the times as one setup being faster than another. The baseline alone averaged anywhere from 4.5 to 9.6 seconds in repeat runs, depending on what else the laptop was doing.

All 25 questions with every answer and score are in [results/evaluation_sheet.xlsx](results/evaluation_sheet.xlsx), and the full report is in [results/REPORT.md](results/REPORT.md).

### What I changed, and why

**Baseline → 2: put the course name on every passage.** In the baseline, the search usually found the right page, yet the assistant said it couldn't find the answer. For one question it had the passage "The course has 28 lectures and 14 tutorials", but nothing in that passage said which course it meant. Now every passage starts with its semester and course, such as `[Semester V: PC303 Introduction to IoT and Embedded Computing]`.

**2 → 3: give the model its passages in the format it was trained on.** Granite has its own layout for documents, and the baseline pasted passages into the chat instead. I compared the formats on 18 separate practice questions, never on the 25, and then ran the test once.

### Does it hold up on new questions?

I chose both changes after seeing the baseline fail, so a better score on the same 25 questions could be luck. Fifteen more questions were written without looking at any results, and were run only after the setup was final.

| 15 new questions | Baseline | Final |
|---|---|---|
| Right | 5 (33%) | **8 (53%)** |
| Easy, of 6 | 2 | 5 |
| Hard, of 6 | 1 | 1 |
| Not in the document, of 3 | 2 | 2 |
| **Made something up** | 5 | 5 |
| Said "can't find it" when it was there | 2 | 0 |
| Incomplete | 3 | 2 |

The gain showed up again, but only on easy questions: three more right, and none got worse. Hard questions did not improve, and it made something up as often as before. Fifteen questions are too few to prove much, so take this as a good sign, not proof. Answers are in [results/holdout](results/holdout/REPORT.md).

### How answers are scored

Each question lists the facts a right answer must contain, and a small script looks for them ([evals/scoring.py](evals/scoring.py)). It is strict, so every answer was then read, and corrected labels are recorded with a reason in [evals/reviews.json](evals/reviews.json). The sheet shows both labels. The script uses no AI model, so you can repeat the automatic scoring offline. An AI assistant helped with the second reading.

| Label | Meaning |
|---|---|
| Correct | Right. For a question the document can't answer: it said so. |
| Incomplete | Nothing false, but part of the answer is missing. An answer that only points to a page counts here. |
| Refused | The answer is in the document, but it said it couldn't find it. |
| Made up | It stated something wrong, or something the document does not say. |

## The three worst failures

Ordered by how much harm the wrong answer could do.

1. **It gets sums wrong, with confidence (H07).** For 240 new students it found the right rule, one student buddy for every 5 students, then wrote "4 senior student buddies (240 students / 5 students per buddy)". The answer is 48. It also added 1.5 and 3 credits to get 5 (H02).
   **Next fix:** let the model write the sum and let ordinary code work it out.
2. **It answers when it should say "not in the document" (N05).** Asked for the maximum number of years to finish the degree, it replied with the credits of the four-year degree. The document sets no maximum.
   **Next fix:** a second short check, "does this passage answer the question?", before the answer is shown.
3. **It can't compare across the whole document (H01).** "Which semester carries the most credits?" needs all eight semester tables, and it only sees three passages, so it said it couldn't find the answer.
   **Next fix:** load the credit tables into a small local database and send counting and comparing questions there.

The other misses are in the evaluation sheet, each with its cause.

## Where this fits in your products

- **Coding Pro, AI enabled campus.** A student or faculty desk that answers from the university's own syllabus and rules, with the page shown. Students' questions stay on campus.
- **Planto, Enterprise Knowledge Agent.** The same idea at small scale: source-backed answers from private documents, using a small model on hardware the customer already owns.
- **Centre of Excellence labs.** Students can take it apart. The whole assistant is about 560 lines of Python, and changing one setting and re-running the test is a ready-made lab exercise.

## Beyond the brief: what else turned up

**1. The curriculum disagrees with itself in six places.** Comparing the credit tables with the course pages turned these up. A university that adopts this curriculum has to settle them first.

| Item | One place says | Another place says |
|---|---|---|
| Program Core total | 54 credits (PDF pages 15 and 18) | 55 credits (page 17) |
| Mathematics III, BS201 | 4 credits (pages 17 and 25) | 3 credits (page 76) |
| Project II, EEC402 | 7 credits (pages 19 and 27) | 7.5 credits (page 125) |
| Environmental Science, AU202 | 0 credits, audit course (pages 20 and 26) | 3 credits (page 89) |
| Mathematics-I course code | BS103 (page 25) | MT-102 (page 39) |
| Sports and Yoga course code | AU101 (page 25) | AU102 (page 46) |

**2. Cutting a syllabus into passages loses the course names.** A syllabus names its course once, at the top. After standard cutting, 258 of the 385 course passages never said which course they were about, and 48 of the 62 course title tables were stuck to other text, usually the end of the course before. Any assistant built on syllabuses is likely to hit this. The fix is 49 lines, in [labels.py](src/campus_rag/labels.py).

**3. A small model needs its own format.** Granite was trained to read documents in a particular layout. Using that layout instead of pasting passages into the chat raised the practice score from 12 to 15 out of 18, with the same model and the same passages.

**4. The PDF reader dropped a line that mattered.** The five stages of design thinking (PDF page 49) are missing from the text it produced, so the assistant is right to say it can't find them. In a check of about 3,700 lines, this was the only lost line that affected a test question.

**5. "Nothing leaves the laptop" is tested, not just claimed.** [test_offline.py](evals/test_offline.py) blocks and records every attempt by the search to reach another computer, and fails if there is one. The language model's address is checked to be this laptop, and the page may only load files from it.

**6. A second test on unseen questions.** It scored 53% there against 68% on the main test, which suggests that 68% flatters it. See [above](#does-it-hold-up-on-new-questions).

## Repeat the test

```bash
uv run python -m evals.run_eval --preset baseline     # also: labels, improved
uv run python -m evals.report baseline labels improved
uv run pytest                                         # includes a test that nothing leaves the laptop

# The 15 unseen questions
uv run python -m evals.run_eval --preset improved --questions evals/holdout_questions.json --folder results/holdout
uv run python -m evals.report baseline improved --folder results/holdout
```

Each run takes a few minutes. It unloads any model Ollama has in memory first, so the start-up time is real.

| Folder | What is in it |
|---|---|
| `src/campus_rag/` | The assistant. `config.py` has every setting, `rag.py` answers, `vector_store.py` searches, `labels.py` names the course of each passage. |
| `evals/` | Questions, scoring and tests |
| `results/` | Answers, report and evaluation sheet |
| `data/` | The PDF and the text read from it |

## Limits

- It knows one document, and each question is answered on its own, without memory of the last one.
- A 3 billion parameter model still makes mistakes, mostly with tables and sums. That is why the page is always shown.
- 25 questions is a small test, and one question is worth 4 points. The 15 unseen questions are a smaller one still.
- It was tested only on a Mac (Apple M1, macOS 15). Every package also has a ready-made build for Windows, Linux and Intel Macs, but it has not been run there.
