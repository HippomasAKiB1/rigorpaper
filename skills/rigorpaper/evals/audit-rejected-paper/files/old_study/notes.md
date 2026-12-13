# Leaf disease classification with a lightweight CNN (old study)
Dataset: PlantVillage, random 80/20 split made with np.random.shuffle (no seed saved).
Configs: baseline CNN; +BatchNorm; +Dropout; +BN+Dropout; +weight decay 1e-4.
Result table (test accuracy): baseline 91.2, +BN 96.8, +Dropout 93.1, +BN+Dropout 98.4, +WD 61.0
Claim: BN + Dropout give a large gain; weight decay causes collapse.
FLOPs: 0.3 GFLOPs (computed by hand).
Compared with ResNet-50 98.9% (number taken from another paper, different split).
