# Exercises

Small, self-contained tasks to try after the session. Each one changes a few lines in the demos.
Run everything in the Codespace or the Docker container, where OpenFHE is already installed.

## 1 · Encrypted average with Paillier *(demos/01_homomorphism.py)*
Paillier can add ciphertexts and multiply a ciphertext by a plain number.
Encrypt the marks of five students, let the "server" compute the encrypted **total**, and decrypt it.
*Question:* why can the server not compute the **average** directly? What does the client have to do instead?

## 2 · Where does the toy scheme break? *(demos/02_noise.py, Step 4)*
Change the size of the secret key `p` from 64 bits to 128 bits and run again.
How many multiplications survive now? Explain the result using the noise bits shown in the table.

## 3 · Spend a different level budget *(demos/03_openfhe_first_steps.py, Step 2)*
Change `DEPTH = 4` to `DEPTH = 8`. What happens to the ring dimension, the key-generation time and the number
of extra multiplications allowed? Why does a larger depth force a larger ring dimension at the same security level?

## 4 · Trade accuracy for speed in the sigmoid *(case_study/fhe_core.py)*
The server evaluates the sigmoid as a polynomial of degree `SIGMOID_DEGREE = 27`.
Try degrees 7, 13 and 59. For each, record the server time and the largest score difference
(`python case_study/run_case_study.py --auto`). Which degree would you choose, and why?
*Hint:* a higher degree needs more levels; if you go above 59, increase `DEPTH` too.

## 5 · Add a feature to the model *(case_study/model.py and fhe_core.py)*
Add `Medu` (mother's education) as a ninth feature in `FEATURES` and retrain with `python case_study/model.py`.
The encrypted pipeline adapts automatically: each student now takes a block of 16 slots instead of 8.
*Questions:* why does a block have to be a power of two for the rotate-and-add sum to work?
How many students now fit in one ciphertext of 2,048 slots?

## 6 · Discussion
The server in the case study learns nothing about students, but the university learns nothing about the model
either, apart from its predictions. Could the university reconstruct the model by asking many queries?
Search for "model extraction attacks" and discuss how a real service might limit this.
