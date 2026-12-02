"""Load a trained classifier and predict the class of an inspection image."""
from pathlib import Path

import torch
from PIL import Image

import config
from ai.data import eval_transform
from ai.model import DefectCNN


class Classifier:
    def __init__(self, checkpoint=None, device="cpu"):
        checkpoint = Path(checkpoint or config.ARTIFACTS / "best.pt")
        if not checkpoint.exists():
            raise FileNotFoundError(f"{checkpoint} not found. Train first: python -m ai.train")
        ck = torch.load(checkpoint, map_location=device, weights_only=False)
        self.class_names = ck["class_names"]
        self.model = DefectCNN(num_classes=len(self.class_names))
        self.model.load_state_dict(ck["model_state_dict"])
        self.model.to(device).eval()                           # eval mode: mandatory for inference
        self.device = device
        self.tf = eval_transform(ck["img_size"], ck["mean"], ck["std"])

    @torch.no_grad()
    def predict(self, image):
        """Return the predicted class name and its probability for one image."""
        if not isinstance(image, Image.Image):
            image = Image.open(image)
        x = self.tf(image.convert("RGB")).unsqueeze(0).to(self.device)   # unsqueeze -> batch of 1: [1,3,H,W]
        probs = torch.softmax(self.model(x), dim=1)[0]                   # scores -> probabilities that sum to 1
        i = int(probs.argmax())
        return self.class_names[i], float(probs[i])

    def is_defect(self, label):
        return label.lower() not in config.GOOD_LABELS
