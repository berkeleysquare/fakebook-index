import cv2
import numpy as np


def load_image(path: str) -> np.ndarray:
    img = cv2.imread(str(path))
    if img is None:
        raise ValueError(f"Could not load image: {path}")
    return img


def to_grayscale(img: np.ndarray) -> np.ndarray:
    if len(img.shape) == 3:
        return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return img


def deskew(img: np.ndarray) -> np.ndarray:
    # Invert so text is white on black, find text pixel coordinates
    _, binary = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(binary > 0))
    if len(coords) < 100:
        return img

    angle = cv2.minAreaRect(coords)[-1]
    # minAreaRect returns angle in [-90, 0); normalize to [-45, 45]
    if angle < -45:
        angle = 90 + angle
    elif angle > 45:
        angle = angle - 90

    if abs(angle) < 0.3:
        return img

    (h, w) = img.shape[:2]
    M = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


def denoise(img: np.ndarray) -> np.ndarray:
    return cv2.fastNlMeansDenoising(img, h=10, templateWindowSize=7, searchWindowSize=21)


def binarize(img: np.ndarray) -> np.ndarray:
    # Adaptive threshold handles uneven lighting from phone photos or yellowed pages
    return cv2.adaptiveThreshold(
        img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10
    )


def crop_margins(img: np.ndarray, frac: float = 0.02) -> np.ndarray:
    h, w = img.shape[:2]
    my, mx = int(h * frac), int(w * frac)
    return img[my:h - my, mx:w - mx]


def preprocess(image_path: str, output_path: str | None = None) -> np.ndarray:
    """Load → grayscale → deskew → denoise → binarize → crop margins."""
    img = load_image(image_path)
    img = to_grayscale(img)
    img = deskew(img)
    img = denoise(img)
    img = binarize(img)
    img = crop_margins(img)
    if output_path:
        cv2.imwrite(output_path, img)
    return img
