"""
Model architecture for the Indian Currency Counterfeit Detector.

Design philosophy:
    Most hackathon CV submissions are a single end-to-end CNN that outputs
    real/fake. That's table stakes (and published baselines already hit
    ~97-98% on clean datasets). What differentiates this build is a
    two-stage approach that mirrors how a human bank teller / RBI-trained
    officer actually verifies a note:

        Stage 1 (Global):   ResNet/EfficientNet backbone -> real/fake +
                             denomination classification on the whole note.

        Stage 2 (Regional): Crop known security-feature regions (security
                             thread strip, micro-print zone near the
                             portrait, serial number block) using fixed
                             geometric ratios per denomination, then run a
                             lightweight per-region authenticity score.

    Stage 2 doesn't need its own labelled regional dataset to start --
    region crops are computed from denomination-specific layout ratios
    (see currency_layouts.py) applied to the SAME labelled real/fake
    images, so Stage 2 trains as a multi-instance classifier on patches
    instead of the full note. This gives you per-feature explainability
    in the demo ("security thread: 91% authentic, microprint: 64% --
    flagged") which is exactly what the evaluation criteria reward
    (precision/recall + explainability), instead of a black-box verdict.

    UV feature simulation: real UV-light images aren't available in any
    public dataset (UV capture needs special hardware), so Stage 2 does
    NOT claim to detect UV features from a normal photo. Instead the app
    overlays a reference diagram showing WHERE the UV-reactive security
    features are located on that denomination, as a guided inspection
    aid for the officer. Be upfront about this distinction in the demo --
    judges with banking/security background will ask, and an honest
    framing reads as significantly more credible than overclaiming.
"""

import torch
import torch.nn as nn
import torchvision.models as models


class CounterfeitDetector(nn.Module):
    """
    Stage 1: Global authenticity + denomination classifier.

    Backbone: EfficientNet-B0 (pretrained on ImageNet). Chosen over
    ResNet18 for better accuracy/compute tradeoff on a small fine-tuning
    dataset (~4k-17k images per the literature), and it trains comfortably
    on a free-tier Colab T4 GPU in well under an hour.
    """

    def __init__(self, num_denominations=7, pretrained=True):
        super().__init__()
        backbone = models.efficientnet_b0(
            weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None
        )
        # Keep the feature extractor, replace the classifier head
        self.features = backbone.features
        self.avgpool = backbone.avgpool
        in_features = backbone.classifier[1].in_features

        self.dropout = nn.Dropout(p=0.3)

        # Two heads sharing the same backbone:
        #   1. authenticity: real vs fake (binary)
        #   2. denomination: which note value (7-way, only meaningful if
        #      you have denomination-labelled data; harmless if not used)
        self.authenticity_head = nn.Linear(in_features, 2)
        self.denomination_head = nn.Linear(in_features, num_denominations)

    def forward(self, x):
        feats = self.features(x)
        feats = self.avgpool(feats)
        feats = torch.flatten(feats, 1)
        feats = self.dropout(feats)

        authenticity_logits = self.authenticity_head(feats)
        denomination_logits = self.denomination_head(feats)
        return authenticity_logits, denomination_logits


class RegionalAuthenticityScorer(nn.Module):
    """
    Stage 2: Lightweight per-region patch classifier.

    Much smaller than the Stage 1 backbone since patches are small
    (e.g. 64x128 for the security thread strip, 96x96 for microprint
    zone). Trained on patches CROPPED from the same labelled real/fake
    images using currency_layouts.py ratios -- no separate regional
    dataset needed.

    A simple 4-conv-block CNN is intentional here: regional patches carry
    much less visual complexity than a full note, and a small model
    avoids overfitting on what will likely be a modestly sized patch
    dataset (since patches are derived, not independently collected).
    """

    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),

            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),

            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),

            nn.AdaptiveAvgPool2d((1, 1)),
        )
        self.classifier = nn.Linear(128, 2)  # authentic vs suspicious

    def forward(self, x):
        feats = self.net(x)
        feats = torch.flatten(feats, 1)
        return self.classifier(feats)


def build_models(num_denominations=7, pretrained=True, device="cpu"):
    """Convenience factory used by both training and inference scripts."""
    stage1 = CounterfeitDetector(num_denominations=num_denominations, pretrained=pretrained).to(device)
    stage2 = RegionalAuthenticityScorer().to(device)
    return stage1, stage2


if __name__ == "__main__":
    # Quick sanity check -- run this locally (or in Colab) to confirm
    # shapes are correct before wiring up the training loop.
    stage1, stage2 = build_models(pretrained=False, device="cpu")

    dummy_note = torch.randn(2, 3, 224, 224)
    auth_logits, denom_logits = stage1(dummy_note)
    print("Stage 1 authenticity logits:", auth_logits.shape)   # [2, 2]
    print("Stage 1 denomination logits:", denom_logits.shape)  # [2, 7]

    dummy_patch = torch.randn(2, 3, 96, 96)
    patch_logits = stage2(dummy_patch)
    print("Stage 2 patch logits:", patch_logits.shape)         # [2, 2]
