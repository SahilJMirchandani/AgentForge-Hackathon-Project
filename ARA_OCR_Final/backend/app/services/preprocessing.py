from pathlib import Path
from typing import List, Tuple, Dict, Any
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import structlog
from app.config import settings

try:
    import cv2
except ImportError:
    cv2 = None

logger = structlog.get_logger(__name__)


class PreprocessingService:
    @staticmethod
    def process_images(document_id: str, images: List[Tuple[int, np.ndarray]]) -> Tuple[List[str], Dict[str, Any]]:
        """
        Process images using OpenCV (with Pillow fallback) for OCR optimization.
        Returns list of saved processed image paths and quality metrics.
        """
        output_dir = Path(settings.processed_dir) / document_id
        output_dir.mkdir(parents=True, exist_ok=True)

        processed_paths = []
        metrics: Dict[str, Any] = {"blur_scores": {}}

        for page_num, img in images:
            try:
                out_path = output_dir / f"page_{page_num}.png"
                if cv2 is not None:
                    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                    laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
                    metrics["blur_scores"][page_num] = laplacian_var

                    max_dim = 2500
                    h, w = img.shape[:2]
                    if h > max_dim or w > max_dim:
                        scale = max_dim / max(h, w)
                        img = cv2.resize(img, (0, 0), fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
                        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

                    denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
                    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                    contrast_enhanced = clahe.apply(denoised)
                    gaussian_blur = cv2.GaussianBlur(contrast_enhanced, (0, 0), 2.0)
                    sharpened = cv2.addWeighted(contrast_enhanced, 1.5, gaussian_blur, -0.5, 0)
                    cv2.imwrite(str(out_path), sharpened)
                else:
                    rgb = img[:, :, ::-1] if img.ndim == 3 and img.shape[2] >= 3 else img
                    pil_img = Image.fromarray(rgb).convert("L")
                    pil_img = ImageEnhance.Contrast(pil_img).enhance(1.3)
                    pil_img = pil_img.filter(ImageFilter.SHARPEN)
                    pil_img.save(str(out_path))
                    metrics["blur_scores"][page_num] = 100.0

                processed_paths.append(str(out_path))
                logger.info("page_processed", document_id=document_id, page=page_num, blur_score=metrics["blur_scores"][page_num])

            except Exception as e:
                logger.error("preprocessing_error", document_id=document_id, page=page_num, error=str(e))

        return processed_paths, metrics
