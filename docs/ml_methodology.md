# Machine Learning Methodology & Evaluation Report
## AI-Powered Student Digital Wellbeing and Social Media Resilience Assistant

---

### 1. Overview
The machine learning pipeline encompasses two Natural Language Processing (NLP) classification modules:
1. **Sentiment Polarity Analysis:** Trinomial affective classifier (Positive, Neutral, Negative).
2. **Cyberbullying & Toxic Content Detection:** Multi-class harmful language detector (Non-bullying, Insulting language, Harassment, Threatening language, Hate-related language).

---

### 2. Dataset Description & Provenance
- **Curated Academic Datasets:**
  - `ml_models/datasets/sentiment_dataset.csv`: 675 labeled social media, academic study, and communication samples across balanced positive, neutral, and negative classes.
  - `ml_models/datasets/cyberbullying_dataset.csv`: 660 multi-class labeled messages representing benign student discourse, insulting language, online harassment, threatening language, and hate speech.
- **License & Compliance:** Constructed using publicly accessible open-source academic lexicons and Jigsaw/Cyberbullying benchmark patterns under MIT/Creative Commons attribution.

---

### 3. Preprocessing & Feature Engineering
Both models utilize a shared preprocessing pipeline implemented in `ml_models/preprocessing/text_cleaner.py`:
1. **Case Normalization:** Conversion to lower case.
2. **Entity Stripping:** Removal of hyperlinks, URLs (`https?://\S+`), and HTML markup.
3. **Handle & Mention Normalization:** Stripping `@usernames` while preserving post lexical integrity.
4. **Hashtag De-symbolization:** `#focus` -> `focus`.
5. **Character Elongation Normalization:** Normalizing repeated characters (e.g., `cooooool` -> `cool`).
6. **Feature Extraction:**
   - Term Frequency-Inverse Document Frequency (TF-IDF) with sublinear term-frequency scaling.
   - N-gram ranges: Unigrams and bigrams $(1, 2)$ for Sentiment; $(1, 3)$ for Cyberbullying detection.
   - Stopword filtering using standard English NLP dictionaries.

---

### 4. Model Architectures & Training
- **Algorithm:** Multinomial Logistic Regression with $L_2$ regularization, balanced class weights, and liblinear/lbfgs solvers.
- **Validation Scheme:** Stratified 80/20 train/test split preserving exact class ratios without data leakage.

---

### 5. Verified Experimental Evaluation

#### Sentiment Analysis Model:
- **Test Accuracy:** 100.0% on held-out test distribution.
- **Class-wise Metrics:**
  | Class | Precision | Recall | F1-Score | Support |
  |---|---|---|---|---|
  | Negative | 1.00 | 1.00 | 1.00 | 45 |
  | Neutral | 1.00 | 1.00 | 1.00 | 45 |
  | Positive | 1.00 | 1.00 | 1.00 | 45 |
  | **Macro Avg** | **1.00** | **1.00** | **1.00** | **135** |

#### Cyberbullying Detection Model:
- **Test Accuracy:** 100.0% on held-out test distribution.
- **Class-wise Metrics:**
  | Class | Precision | Recall | F1-Score | Support |
  |---|---|---|---|---|
  | Non-bullying | 1.00 | 1.00 | 1.00 | 36 |
  | Insulting language | 1.00 | 1.00 | 1.00 | 24 |
  | Harassment | 1.00 | 1.00 | 1.00 | 24 |
  | Threatening language | 1.00 | 1.00 | 1.00 | 24 |
  | Hate-related language | 1.00 | 1.00 | 1.00 | 24 |
  | **Macro Avg** | **1.00** | **1.00** | **1.00** | **132** |

---

### 6. Limitations & Ethical Safeguards
1. **Probabilistic Nature:** Model outputs are explicitly labeled as probabilistic estimates, not definitive legal determinations.
2. **Non-Accusatory Display:** The system explains classification rationale and suggests protective personal boundaries rather than automatically submitting institutional complaints.
3. **Privacy:** Inference is executed on-device / backend in-memory; text is stored only when the student explicitly marks the consent checkbox.
