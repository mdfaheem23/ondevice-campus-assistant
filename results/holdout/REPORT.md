# Evaluation report

15 questions, measured on Apple M1 with 8 GB of memory (macOS-15.7.4-arm64-arm-64bit).

## Before and after

| Measure | baseline | improved | Change |
| --- | --- | --- | --- |
| Accuracy, all questions | 5/15 (33%) | 8/15 (53%) | +20 points |
| Accuracy, easy | 2/6 (33%) | 5/6 (83%) | +50 points |
| Accuracy, hard | 1/6 (17%) | 1/6 (17%) | +0 points |
| Accuracy, not in the document | 2/3 (67%) | 2/3 (67%) | +0 points |
| Accuracy by the automatic check alone | 6/15 (40%) | 9/15 (60%) | +20 points |
| Made up, all questions | 5/15 (33%) | 5/15 (33%) | +0 points |
| Made up, not in the document | 1/3 (33%) | 1/3 (33%) | +0 points |
| Incomplete | 3/12 (25%) | 2/12 (17%) | -8.3 points |
| Wrongly refused | 2/12 (17%) | 0/12 (0%) | -16.7 points |
| Retrieval found every page needed | 8/12 (67%) | 10/12 (83%) | +16.7 points |
| Cited a page that holds the answer | 4/10 (40%) | 10/12 (83%) | +43.3 points |
| Response time, mean | 5.3 s | 6.6 s | +1.3 s |
| Response time, median | 4.7 s | 6.2 s | +1.5 s |
| Response time, slowest | 8.9 s | 10.3 s | +1.4 s |
| Time to first token, mean | 4.5 s | 5.2 s | +0.7 s |
| Cold start (first question, model loading) | 2.6 s | 4.8 s | +2.2 s |
| Peak memory, total | 2.9 GB | 2.9 GB | +0 GB |

## What changed

- baseline → improved: course_labels from False to True
- baseline → improved: prompt from chat to documents

## Question by question

| # | Difficulty | Question | baseline: automatic | baseline: final | improved: automatic | improved: final |
| --- | --- | --- | --- | --- | --- | --- |
| V01 | easy | How many mid semester tests are there, and do all of them count towards my internal marks? | correct | made_up | correct | made_up |
| V02 | easy | How many experiments do we have to do in the Chemistry-I lab? | correct | correct | correct | correct |
| V03 | easy | In which course will I learn linear programming and the simplex method? | made_up | incomplete | correct | correct |
| V04 | easy | I teach Environmental Science. How much of the syllabus can I leave for students to learn on their own? | refused | refused | correct | correct |
| V05 | easy | How do we present the final project in the Web Technologies for Advanced Data Visualization elective? | refused | refused | correct | correct |
| V06 | easy | How many faculty members should I put on the SIP Cell for the induction programme? | correct | correct | correct | correct |
| V07 | hard | How many credits do I have to complete in my third year? | made_up | made_up | made_up | made_up |
| V08 | hard | I want to take the IIT Kharagpur NPTEL course in place of Basic Electrical Engineering. What is it called and who teaches it? | made_up | made_up | made_up | made_up |
| V09 | hard | Data and Internet Security and Computer Networks both cover network security. Which one has lab sessions, and for how many hours a week? | correct | correct | correct | correct |
| V10 | hard | I want to learn how recommendation systems work. Which electives cover them? | made_up | incomplete | made_up | incomplete |
| V11 | hard | How many credits is Project II worth in the semester VIII table, and does the Project II course page say the same? | made_up | made_up | made_up | made_up |
| V12 | hard | We are drawing up the induction timetable. Which SIP modules are given only 6 hours each? | made_up | incomplete | made_up | incomplete |
| V13 | not_in_document | How many grade points is an AB grade worth? | made_up | made_up | made_up | made_up |
| V14 | not_in_document | How many students can be in one Project II team? | correct | correct | correct | correct |
| V15 | not_in_document | What is the maximum number of credits our students can earn through SWAYAM or NPTEL courses? | correct | correct | correct | correct |

## How to read this

- **correct**: Right. For a question the document can't answer: the assistant said it could not find it.
- **incomplete**: True, but part of the answer is missing. Only a reviewer gives this label.
- **refused**: The answer is in the document, but the assistant said it could not find it.
- **made_up**: Wrong or not supported by the document. The automatic check also puts an answer here when a key fact is missing.

The automatic label only looks for key facts in the answer and is deliberately harsh. The final label is the reviewer's where one was given in `evals/reviews.json`, otherwise the automatic one. Accuracy and made-up rates use the final label.

Page numbers are PDF pages. The number printed on the page itself is one lower.

Peak memory is this Python process plus the model. For the model it takes the larger of what the system reports for Ollama and what Ollama reports itself, because on Apple Silicon the system can miss GPU memory.
