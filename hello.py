import os 

dataset = "dataset"
for filename in os.listdir(dataset):
    if filename.endswith(".BMP") AND  filename.startswith("index")