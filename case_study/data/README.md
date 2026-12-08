# Data: UCI Student Performance (mathematics course)

`student-mat.csv` contains 395 records from two Portuguese secondary schools, with 33 attributes
(demographic, social and school-related information, and the period grades G1, G2 and the final grade G3, each 0–20).

**Source.** Cortez, P. (2008). *Student Performance* [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5TG7T

**Paper.** P. Cortez and A. Silva. *Using Data Mining to Predict Secondary School Student Performance.*
Proceedings of the 5th Future Business Technology Conference (FUBUTEC 2008), pp. 5–12, Porto, Portugal.

**Licence.** Creative Commons Attribution 4.0 International (CC BY 4.0), as stated on the UCI dataset page.
This copy is comma-separated (the original uses semicolons); the records are unchanged.

**How the case study uses it.** A student is labelled *at risk* when the final grade G3 is below 10 of 20.
The model uses eight attributes available after the first term (see `../model.py`).
`test_students.csv` is the held-out 20% split written by `model.py`.
