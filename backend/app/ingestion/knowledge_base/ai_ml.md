# AI and Machine Learning Interview Preparation — Role: AI/ML Engineer
# Source: PrepPilot AI curated knowledge base, based on standard ML curriculum

## Machine Learning Fundamentals

Machine Learning: Programs that learn from data to make predictions or decisions without being explicitly programmed.

Types of ML:
- Supervised Learning: Labeled training data. Goal: learn a mapping from inputs to outputs.
  Examples: Linear regression, logistic regression, decision trees, SVMs, neural networks.
- Unsupervised Learning: Unlabeled data. Goal: discover structure.
  Examples: K-means clustering, hierarchical clustering, PCA, autoencoders.
- Reinforcement Learning: Agent learns by interacting with an environment to maximize reward.
- Semi-supervised: Mix of labeled and unlabeled data.

Bias-Variance Tradeoff:
- High bias (underfitting): Model too simple; can't capture underlying pattern. High training and test error.
- High variance (overfitting): Model too complex; memorizes training data. Low training error, high test error.
- Goal: Find the sweet spot using regularization (L1/Lasso, L2/Ridge), dropout, cross-validation.

Regularization:
- L1 (Lasso): Adds sum of absolute values of weights. Produces sparse models (some weights become 0).
- L2 (Ridge): Adds sum of squared weights. Distributes weights more evenly.
- Dropout (Neural Networks): Randomly drops neurons during training to prevent co-adaptation.

## Model Evaluation Metrics

For classification:
- Accuracy: Correct / Total. Misleading for imbalanced datasets.
- Precision: TP / (TP + FP). How many predicted positives were actually positive?
- Recall (Sensitivity): TP / (TP + FN). How many actual positives were found?
- F1-Score: Harmonic mean of precision and recall. Good for imbalanced data.
- ROC-AUC: Area under the Receiver Operating Characteristic curve. Measures separability.

For regression:
- MAE (Mean Absolute Error): Average absolute difference. Robust to outliers.
- MSE (Mean Squared Error): Average squared difference. Penalizes large errors heavily.
- RMSE: Square root of MSE. Same units as target.
- R² (Coefficient of Determination): Proportion of variance explained. 1 = perfect fit.

## Deep Learning

Neural Network: Layers of interconnected neurons. Input → Hidden layers → Output.
Activation functions: ReLU (most common), Sigmoid (output layer for binary), Softmax (multiclass output), Tanh.
Backpropagation: Compute gradients via chain rule; update weights using gradient descent.
Batch Gradient Descent vs SGD vs Mini-batch: Trade-off between accuracy of gradient estimation and speed.
Optimizers: Adam (adaptive learning rates), SGD + Momentum, RMSprop.

CNN (Convolutional Neural Network): Spatial feature extraction. Used for images.
RNN (Recurrent Neural Network): Sequential data. Vanishing gradient problem.
LSTM (Long Short-Term Memory): Solves vanishing gradient via cell state and gates.
Transformer: Self-attention mechanism. Foundation of BERT, GPT, Granite, and modern LLMs.

## NLP and Large Language Models

Tokenization: Split text into tokens (words, subwords, characters).
Embeddings: Dense vector representations of tokens/words capturing semantic relationships.
Attention mechanism: Weights importance of each token when encoding another token.
BERT: Bidirectional encoder. Good for understanding tasks (classification, NER, QA).
GPT: Autoregressive decoder. Good for generation tasks.

Prompt Engineering: Craft prompts to guide LLM outputs. Techniques: zero-shot, few-shot, chain-of-thought.
RAG (Retrieval-Augmented Generation): Combine retrieval from a knowledge base with LLM generation to ground responses in facts.
Fine-tuning: Adapt a pretrained model to a specific task using domain-specific labeled data.
PEFT (Parameter-Efficient Fine-Tuning): LoRA, Adapters — fine-tune only a small subset of parameters.

## MLOps

MLOps: Practices for deploying, monitoring, and maintaining ML models in production.

ML Pipeline: Data ingestion → Feature engineering → Model training → Evaluation → Deployment → Monitoring.
Feature Store: Centralized repository for reusable features. Ensures training-serving consistency.
Model versioning: Track model artifacts, hyperparameters, metrics (MLflow, Weights & Biases).
Model drift: Performance degrades over time as data distribution changes. Monitor with statistical tests.
A/B Testing: Serve two model versions to different user segments to compare performance.

## Common AI/ML Interview Questions

1. Explain the difference between bagging and boosting.
   Bagging (Bootstrap Aggregating): Train multiple models on random subsets; average predictions. Reduces variance. Example: Random Forest.
   Boosting: Train models sequentially; each corrects previous model's errors. Reduces bias. Examples: AdaBoost, XGBoost, LightGBM.

2. How do you handle imbalanced datasets?
   Oversampling minority class (SMOTE), undersampling majority, class weights in loss function, using F1/AUC instead of accuracy.

3. What is cross-validation and why is it important?
   K-fold CV: Split data into K folds; train on K-1 folds, test on 1; repeat K times; average scores. Reduces overfitting in model selection.

4. Explain how gradient descent works.
   Start with random weights, compute loss, calculate gradient of loss with respect to weights, update weights in opposite direction of gradient by a step size (learning rate).

5. What are the challenges of deploying an LLM in production?
   Latency, cost of inference, context length limits, hallucinations, prompt injection, monitoring for drift, compliance and data privacy.
