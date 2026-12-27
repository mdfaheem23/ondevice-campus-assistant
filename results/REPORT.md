# Evaluation report

25 questions, measured on Apple M1 with 8 GB of memory (macOS-15.7.4-arm64-arm-64bit).

## Before and after

| Measure | baseline | labels | improved |
| --- | --- | --- | --- |
| Accuracy, all questions | 9/25 (36%) | 11/25 (44%) | 17/25 (68%) |
| Accuracy, easy | 4/10 (40%) | 6/10 (60%) | 8/10 (80%) |
| Accuracy, hard | 1/10 (10%) | 1/10 (10%) | 5/10 (50%) |
| Accuracy, not in the document | 4/5 (80%) | 4/5 (80%) | 4/5 (80%) |
| Accuracy by the automatic check alone | 9/25 (36%) | 11/25 (44%) | 17/25 (68%) |
| Made up, all questions | 7/25 (28%) | 6/25 (24%) | 4/25 (16%) |
| Made up, not in the document | 1/5 (20%) | 1/5 (20%) | 1/5 (20%) |
| Incomplete | 1/20 (5%) | 3/20 (15%) | 1/20 (5%) |
| Wrongly refused | 8/20 (40%) | 5/20 (25%) | 3/20 (15%) |
| Retrieval found every page needed | 15/20 (75%) | 17/20 (85%) | 17/20 (85%) |
| Cited a page that holds the answer | 10/12 (83%) | 12/15 (80%) | 16/17 (94%) |
| Response time, mean | 8.2 s | 5.8 s | 6.8 s |
| Response time, median | 7.7 s | 5.0 s | 6.6 s |
| Response time, slowest | 18.6 s | 12.5 s | 11.6 s |
| Time to first token, mean | 6.5 s | 4.5 s | 5.1 s |
| Cold start (first question, model loading) | 2.5 s | 6.1 s | 5.8 s |
| Peak memory, total | 2.8 GB | 2.9 GB | 2.9 GB |

## What changed

- baseline → labels: course_labels from False to True
- labels → improved: prompt from chat to documents

## Question by question

| # | Difficulty | Question | baseline: automatic | baseline: final | labels: automatic | labels: final | improved: automatic | improved: final |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E01 | easy | How many credits does a student need in total to complete this B.Tech programme? | correct | correct | made_up | made_up | correct | correct |
| E02 | easy | If I score 75 marks in a course, which grade will I get? | made_up | made_up | made_up | made_up | correct | correct |
| E03 | easy | What are the five stages of the design thinking process taught in the Design Thinking course? | refused | refused | refused | refused | refused | refused |
| E04 | easy | How many lectures and how many tutorials are there in the Universal Human Values-II course? | refused | refused | correct | correct | correct | correct |
| E05 | easy | How many lines of code should the project in the Lab on Software Tools and Techniques have? | correct | correct | correct | correct | correct | correct |
| E06 | easy | Which programming languages or tools will students use in the Statistical Analysis and Computing course? | correct | correct | correct | correct | correct | correct |
| E07 | easy | Which two hardware boards do students work with in the IoT and Embedded Computing labs? | refused | refused | refused | refused | refused | refused |
| E08 | easy | Which emulator is suggested for building CPU scheduling in the Operating Systems lab? | correct | correct | correct | correct | correct | correct |
| E09 | easy | Which elective should I take if I want to study federated learning and differential privacy? | refused | refused | correct | correct | correct | correct |
| E10 | easy | How many hours of the student induction program are set aside for physical health and related activities? | refused | refused | correct | correct | correct | correct |
| H01 | hard | Which semester carries the most credits, and how many credits is it? | refused | refused | refused | refused | refused | refused |
| H02 | hard | If I complete both summer internships, how many credits do I earn altogether, and how long is each one? | made_up | made_up | made_up | incomplete | made_up | made_up |
| H03 | hard | I got 35% in the internal assessment and 80% in the end semester exam of a theory course. Do I pass? | refused | refused | refused | refused | correct | correct |
| H04 | hard | How is the split between internal and end semester marks in Engineering Economics different from the general scheme suggested for theory courses? | made_up | made_up | refused | refused | correct | correct |
| H05 | hard | The curriculum gives two different totals for Program Core credits. What are the two figures, and which one fits the overall 163 credits? | made_up | made_up | made_up | made_up | correct | correct |
| H06 | hard | Which professional elective slots have to be chosen from Computer Vision, Natural Language Processing or Speech Processing, and in which semesters are they? | made_up | incomplete | made_up | incomplete | correct | correct |
| H07 | hard | We are admitting 240 new students. Going by the induction guide, how many faculty mentors and how many senior student buddies do we need? | correct | correct | correct | correct | made_up | made_up |
| H08 | hard | I want to learn graph neural networks, and I also want to deploy models on mobile devices. Which elective covers each of these? | refused | refused | made_up | made_up | correct | correct |
| H09 | hard | Which Program Core courses are worth 4.5 credits, and which semester are they taught in? | made_up | made_up | made_up | incomplete | made_up | incomplete |
| H10 | hard | Among the Physics-I options, what background does Quantum Mechanics for Engineers expect compared with Introduction to Mechanics? | made_up | made_up | made_up | made_up | made_up | made_up |
| N01 | not_in_document | What minimum attendance percentage do I need to be allowed to sit the end semester exam? | correct | correct | correct | correct | correct | correct |
| N02 | not_in_document | How many extra credits does a student need to earn a B.Tech with Honours or a minor degree? | correct | correct | correct | correct | correct | correct |
| N03 | not_in_document | What is the minimum stipend a company must pay a student during Summer Internship I? | correct | correct | correct | correct | correct | correct |
| N04 | not_in_document | In which course will students learn the transformer architecture behind chatbots like ChatGPT? | correct | correct | correct | correct | correct | correct |
| N05 | not_in_document | What is the maximum number of years a student can take to finish the degree? | made_up | made_up | made_up | made_up | made_up | made_up |

## How to read this

- **correct**: Right. For a question the document can't answer: the assistant said it could not find it.
- **incomplete**: True, but part of the answer is missing. Only a reviewer gives this label.
- **refused**: The answer is in the document, but the assistant said it could not find it.
- **made_up**: Wrong or not supported by the document. The automatic check also puts an answer here when a key fact is missing.

The automatic label only looks for key facts in the answer and is deliberately harsh. The final label is the reviewer's where one was given in `evals/reviews.json`, otherwise the automatic one. Accuracy and made-up rates use the final label.

Page numbers are PDF pages. The number printed on the page itself is one lower.

Peak memory is this Python process plus the model. For the model it takes the larger of what the system reports for Ollama and what Ollama reports itself, because on Apple Silicon the system can miss GPU memory.
