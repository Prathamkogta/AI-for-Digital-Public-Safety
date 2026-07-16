from pathlib import Path
from inference import ScamClassifier
model_dir = Path('G:/My Drive/ps6-public-safety/fraud-shield/models/scam_classifier_final')
clf = ScamClassifier(model_dir=model_dir)
result = clf.classify('Share the OTP sent to your number to claim your prize')
print(result)