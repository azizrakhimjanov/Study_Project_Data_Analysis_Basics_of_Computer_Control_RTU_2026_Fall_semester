# Presentation outline (30 points) – about 12–14 slides, 8–10 minutes
1. Title + one-sentence goal
2. The production process (photo/diagram of the line) – part 1: inputs, outputs, motion elements, task, construction
3. System architecture (Camera → AI → SCADA ↔ OPC UA ↔ PLC)
4. Dataset: source, number of images, classes, class balance (bar chart) – *"Description and sources of data"*
5. Data preparation: resize, standardization, augmentation, split, imbalance handling
6. Model: diagram of the CNN (conv blocks, residual block, dropout), loss, optimizer, LR scheduler
7. Training: loss curves, chosen hyper-parameters, checkpointing
8. Evaluation: confusion matrix, precision/recall, ROC + AUC, filters/feature maps
9. Integration: how a camera image becomes a PLC action
10–12. SCADA screenshots: main, process x2, statistics, PLC simulation, log
13. (optional) OPC UA demo
14. Conclusions, problems met, possible improvements
Tip: every number on a slide must come from `artifacts/metrics.json` or a screenshot.
