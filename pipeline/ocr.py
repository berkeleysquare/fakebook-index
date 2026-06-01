import numpy as np

_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        from paddleocr import PaddleOCR
        # PaddleOCR 3.x API.  We do deskew ourselves, so skip doc-level
        # orientation and unwarping models — saves ~1s per image.
        _engine = PaddleOCR(
            lang='en',
            use_textline_orientation=True,   # handles 180°-flipped lines
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
        )
    return _engine


def run_ocr(image: np.ndarray | str) -> list[dict]:
    """
    Run PaddleOCR 3.x on an image (numpy array or file path).
    Returns a list of dicts sorted top-to-bottom, left-to-right:
      { text, confidence, bbox, top_y, left_x }
    bbox is [x1, y1, x2, y2] (axis-aligned).
    """
    # PaddleOCR requires a 3-channel image; convert grayscale output from preprocess
    if isinstance(image, np.ndarray) and image.ndim == 2:
        image = np.stack([image] * 3, axis=-1)

    results = _get_engine().predict(image)

    if not results:
        return []

    r = results[0]
    texts  = r.get('rec_texts', [])
    scores = r.get('rec_scores', [])
    boxes  = r.get('rec_boxes', [])   # each box: [x1, y1, x2, y2]

    lines = []
    for text, conf, box in zip(texts, scores, boxes):
        x1, y1, x2, y2 = box
        lines.append({
            'text': text.strip(),
            'confidence': float(conf),
            'bbox': box,
            'top_y': float(y1),
            'left_x': float(x1),
        })

    # Row-bucket by ~20px bands, then left-to-right within each row
    lines.sort(key=lambda r: (round(r['top_y'] / 20) * 20, r['left_x']))
    return lines
