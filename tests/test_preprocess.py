import unittest

import numpy as np

from src.config import CFG
from src.config import torch

if torch is not None:
    from src.perception.preprocess import preprocess


@unittest.skipIf(torch is None, "torch is not installed in this environment")
class TestPreprocess(unittest.TestCase):
    def test_preprocess_tensor_shape(self):
        frame = np.zeros((240, 320, 3), dtype=np.uint8)
        tensor = preprocess(frame)

        self.assertEqual(tuple(tensor.shape), (1, 3, CFG["img_size"], CFG["img_size"]))


if __name__ == "__main__":
    unittest.main()
