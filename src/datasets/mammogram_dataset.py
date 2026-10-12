import torch
from torch.utils.data import Dataset
from PIL import Image
import numpy as np


class MammogramDataset(Dataset):

    def __init__(
        self,
        dataframe,
        image_size=384,
        mode="supervised",
        transform=None
    ):
        self.df = dataframe.reset_index(drop=True)
        self.image_size = image_size
        self.mode = mode
        self.transform = transform

        if mode not in ["ssl", "supervised"]:
            raise ValueError(
                "mode must be either 'ssl' or 'supervised'"
            )

    def __len__(self):
        return len(self.df)

    def load_image(self, image_path):
        """
        Load and preprocess one mammogram.
        Returns a grayscale PIL image.
        """

        # Load grayscale
        image = Image.open(image_path).convert("L")

        # Convert to numpy
        image = np.array(image).astype(np.float32)

        # -----------------------------------------
        # Percentile normalization
        # -----------------------------------------
        nonzero = image[image > 0]

        if len(nonzero) > 0:

            low = np.percentile(nonzero, 0.5)
            high = np.percentile(nonzero, 99.5)

            if high > low:
                image = np.clip(image, low, high)
                image = (image - low) / (high - low)

        # -----------------------------------------
        # Breast-region crop
        # -----------------------------------------
        mask = image > 0.02

        rows = np.where(mask.any(axis=1))[0]
        cols = np.where(mask.any(axis=0))[0]

        if len(rows) > 0 and len(cols) > 0:

            y1, y2 = rows[0], rows[-1] + 1
            x1, x2 = cols[0], cols[-1] + 1

            image = image[y1:y2, x1:x2]

        # -----------------------------------------
        # Resize
        # -----------------------------------------
        image = Image.fromarray(
            (image * 255).astype(np.uint8)
        )

        image = image.resize(
            (self.image_size, self.image_size),
            Image.Resampling.LANCZOS
        )

        return image

    def to_tensor(self, image):
        """
        Convert grayscale PIL image to
        3-channel PyTorch tensor.
        """

        image = np.array(image).astype(np.float32) / 255.0

        # Grayscale → 3 channels
        image = np.stack(
            [image, image, image],
            axis=0
        )

        image = torch.tensor(
            image,
            dtype=torch.float32
        )

        return image

    def __getitem__(self, idx):

        row = self.df.iloc[idx]

        # Load processed mammogram
        image = self.load_image(row["jpg_path"])

        # =========================================
        # SSL MODE
        # =========================================
        if self.mode == "ssl":

            if self.transform is not None:

                view1 = self.transform(image)
                view2 = self.transform(image)

            else:

                view1 = self.to_tensor(image)
                view2 = self.to_tensor(image)

            return view1, view2

        # =========================================
        # SUPERVISED MODE
        # =========================================
        else:

            if self.transform is not None:
                image = self.transform(image)
            else:
                image = self.to_tensor(image)

            label = torch.tensor(
                row["cancer_label"],
                dtype=torch.long
            )

            return image, label