"""Image-based auto-tagging with WD14-style taggers (SmilingWolf ONNX models).

Frames are sampled at even intervals across a video, each frame is run
through the tagger, and tags that appear in enough frames are returned.

This module has no Qt dependency so it can be used and tested on its own.
"""

import csv
import math
import os
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import cv2
import numpy as np


HF_BASE_URL = "https://huggingface.co/{repo}/resolve/main/{filename}"

# Display name -> Hugging Face repository
MODELS = {
    "wd-vit-tagger-v3": "SmilingWolf/wd-vit-tagger-v3",
    "wd-swinv2-tagger-v3": "SmilingWolf/wd-swinv2-tagger-v3",
    "wd-convnext-tagger-v3": "SmilingWolf/wd-convnext-tagger-v3",
    "wd-eva02-large-tagger-v3": "SmilingWolf/wd-eva02-large-tagger-v3",
    "wd-v1-4-moat-tagger-v2": "SmilingWolf/wd-v1-4-moat-tagger-v2",
    "wd-v1-4-swinv2-tagger-v2": "SmilingWolf/wd-v1-4-swinv2-tagger-v2",
}
DEFAULT_MODEL = "wd-vit-tagger-v3"

MODEL_FILE = "model.onnx"
TAGS_FILE = "selected_tags.csv"

# Category ids used in selected_tags.csv
CATEGORY_GENERAL = 0
CATEGORY_CHARACTER = 4
CATEGORY_RATING = 9

# Tags whose underscores are part of the tag (emoticons), not word separators
KAOMOJI = {
    "0_0", "(o)_(o)", "+_+", "+_-", "._.", "<o>_<o>", "<|>_<|>", "=_=",
    ">_<", "3_3", "6_9", ">_o", "@_@", "^_^", "o_o", "u_u", "x_x",
    "|_|", "||_||",
}


# Execution device choices -> ONNX Runtime providers to try, in order
DEVICE_AUTO = "auto"
DEVICE_DIRECTML = "directml"
DEVICE_CUDA = "cuda"
DEVICE_CPU = "cpu"
DEVICES = {
    DEVICE_AUTO: "Auto (GPU if available)",
    DEVICE_DIRECTML: "DirectML (Windows GPU)",
    DEVICE_CUDA: "CUDA (NVIDIA GPU)",
    DEVICE_CPU: "CPU",
}
_DEVICE_PROVIDERS = {
    DEVICE_AUTO: ["CUDAExecutionProvider", "DmlExecutionProvider",
                  "CoreMLExecutionProvider"],
    DEVICE_DIRECTML: ["DmlExecutionProvider"],
    DEVICE_CUDA: ["CUDAExecutionProvider"],
    DEVICE_CPU: [],
}
PROVIDER_LABELS = {
    "DmlExecutionProvider": "DirectML",
    "CUDAExecutionProvider": "CUDA",
    "CoreMLExecutionProvider": "CoreML",
    "CPUExecutionProvider": "CPU",
}


@dataclass
class AutoTagSettings:
    """User-adjustable settings for image-based auto-tagging."""
    model: str = DEFAULT_MODEL
    device: str = DEVICE_AUTO
    # Frames are taken every `interval_minutes`, but never fewer than
    # `frame_count` or more than `max_frames`. interval_minutes = 0 means
    # always take exactly `frame_count` frames.
    frame_count: int = 10
    interval_minutes: float = 5.0
    max_frames: int = 60
    general_threshold: float = 0.35
    character_threshold: float = 0.85
    min_frame_ratio: float = 0.2
    include_characters: bool = True
    include_rating: bool = False


@dataclass
class TagResult:
    """A tag chosen for a video."""
    name: str
    category: int
    score: float        # highest score seen in any frame
    frame_hits: int     # number of frames where the score passed the threshold


def get_models_dir() -> Path:
    """Directory where tagger models are cached."""
    models_dir = Path.home() / ".video_manager" / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    return models_dir


def get_model_dir(model: str) -> Path:
    return get_models_dir() / model


def is_model_downloaded(model: str) -> bool:
    model_dir = get_model_dir(model)
    return (model_dir / MODEL_FILE).exists() and (model_dir / TAGS_FILE).exists()


def download_model(model: str,
                   progress: Optional[Callable[[str, int, int], None]] = None,
                   is_cancelled: Optional[Callable[[], bool]] = None) -> Path:
    """
    Download the ONNX model and tag list from Hugging Face if missing.

    progress(filename, downloaded_bytes, total_bytes) is called while
    downloading; total_bytes is 0 when the server does not report a size.
    """
    if model not in MODELS:
        raise ValueError(f"Unknown model: {model}")

    model_dir = get_model_dir(model)
    model_dir.mkdir(parents=True, exist_ok=True)

    for filename in (TAGS_FILE, MODEL_FILE):
        target = model_dir / filename
        if target.exists():
            continue

        url = HF_BASE_URL.format(repo=MODELS[model], filename=filename)
        partial = target.with_suffix(target.suffix + ".part")
        request = urllib.request.Request(url, headers={"User-Agent": "video-manager"})
        with urllib.request.urlopen(request, timeout=60) as response, \
                open(partial, "wb") as out:
            total = int(response.headers.get("Content-Length") or 0)
            downloaded = 0
            while True:
                if is_cancelled and is_cancelled():
                    out.close()
                    partial.unlink(missing_ok=True)
                    raise InterruptedError("Download cancelled")
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                downloaded += len(chunk)
                if progress:
                    progress(filename, downloaded, total)
        os.replace(partial, target)

    return model_dir


def frames_for_duration(duration_seconds: float, settings: AutoTagSettings) -> int:
    """How many frames to sample from a video of the given length."""
    minimum = max(1, settings.frame_count)
    if settings.interval_minutes <= 0 or duration_seconds <= 0:
        return minimum
    by_interval = math.ceil(duration_seconds / (settings.interval_minutes * 60))
    maximum = max(minimum, settings.max_frames)
    return min(max(by_interval, minimum), maximum)


def extract_frames(video_path: str, count: int,
                   edge_margin: float = 0.05,
                   settings: Optional[AutoTagSettings] = None) -> list[np.ndarray]:
    """
    Grab frames (BGR) spread evenly across the video.

    If `settings` is given, the number of frames is worked out from the
    video's length with frames_for_duration(); otherwise `count` is used.
    The first and last `edge_margin` of the video are skipped, since they
    are often black frames, logos or credits.
    """
    frames: list[np.ndarray] = []
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return frames

    try:
        frame_total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if settings is not None:
            fps = cap.get(cv2.CAP_PROP_FPS)
            duration = frame_total / fps if fps > 0 else 0.0
            count = frames_for_duration(duration, settings)
        if frame_total <= 0 or count <= 0:
            return frames

        start = frame_total * edge_margin
        end = frame_total * (1 - edge_margin)
        if count == 1:
            positions = [int((start + end) / 2)]
        else:
            step = (end - start) / (count - 1)
            positions = [int(start + step * i) for i in range(count)]

        for pos in sorted(set(positions)):
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(pos, frame_total - 1))
            ret, frame = cap.read()
            if ret and frame is not None:
                frames.append(frame)
    finally:
        cap.release()

    return frames


def _import_onnxruntime():
    try:
        import onnxruntime as ort
    except ImportError as e:
        raise RuntimeError(
            "onnxruntime is not installed.\n" + _install_hint(DEVICE_AUTO)
        ) from e
    return ort


def _install_hint(device: str) -> str:
    if device == DEVICE_CUDA:
        return ("Install the CUDA build: pip uninstall -y onnxruntime "
                "onnxruntime-directml && pip install onnxruntime-gpu")
    return ("On Windows install the DirectML build: pip uninstall -y onnxruntime "
            "onnxruntime-gpu && pip install onnxruntime-directml")


def available_devices() -> list[str]:
    """Execution providers the installed onnxruntime offers, as labels."""
    try:
        ort = _import_onnxruntime()
    except RuntimeError:
        return []
    return [PROVIDER_LABELS.get(p, p) for p in ort.get_available_providers()
            if p != "AzureExecutionProvider"]


def format_tag_name(name: str) -> str:
    """Convert a Danbooru-style tag to a readable tag name."""
    if name in KAOMOJI:
        return name
    return name.replace("_", " ")


class WD14Tagger:
    """Runs a WD14-style ONNX tagger on BGR images."""

    def __init__(self, model_dir: Path, device: str = DEVICE_AUTO):
        ort = _import_onnxruntime()
        available = ort.get_available_providers()
        wanted = _DEVICE_PROVIDERS.get(device, _DEVICE_PROVIDERS[DEVICE_AUTO])
        gpu_providers = [p for p in wanted if p in available]

        if device in (DEVICE_DIRECTML, DEVICE_CUDA) and not gpu_providers:
            raise RuntimeError(
                f"{DEVICES[device]} is not available in this onnxruntime "
                f"(available: {', '.join(available)}).\n"
                + _install_hint(device)
            )

        model_path = str(model_dir / MODEL_FILE)
        self.fallback_reason = ""
        try:
            self.session = self._create_session(ort, model_path,
                                                gpu_providers + ["CPUExecutionProvider"])
        except Exception as e:
            if not gpu_providers:
                raise
            # GPU session failed (driver, memory...): retry on the CPU
            self.fallback_reason = str(e).splitlines()[0][:200]
            self.session = self._create_session(ort, model_path,
                                                ["CPUExecutionProvider"])
        model_input = self.session.get_inputs()[0]
        self.input_name = model_input.name
        # Input is NHWC: [batch, height, width, 3]
        size = model_input.shape[1]
        self.input_size = size if isinstance(size, int) and size > 0 else 448

        self.tag_names: list[str] = []
        self.tag_categories: list[int] = []
        with open(model_dir / TAGS_FILE, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.tag_names.append(row["name"])
                self.tag_categories.append(int(row["category"]))
        self.tag_categories_arr = np.array(self.tag_categories)

    @staticmethod
    def _create_session(ort, model_path: str, providers: list[str]):
        options = ort.SessionOptions()
        if "DmlExecutionProvider" in providers:
            # DirectML does not support memory pattern optimisation or
            # parallel execution; ONNX Runtime requires these to be off.
            options.enable_mem_pattern = False
            options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        return ort.InferenceSession(model_path, sess_options=options,
                                    providers=providers)

    @property
    def active_provider(self) -> str:
        """Human-readable name of the device actually running the model."""
        provider = self.session.get_providers()[0]
        return PROVIDER_LABELS.get(provider, provider)

    def preprocess(self, frame: np.ndarray) -> np.ndarray:
        """Pad to a white square, resize, and return float32 BGR (no scaling)."""
        height, width = frame.shape[:2]
        side = max(height, width)
        top = (side - height) // 2
        left = (side - width) // 2
        square = cv2.copyMakeBorder(
            frame, top, side - height - top, left, side - width - left,
            borderType=cv2.BORDER_CONSTANT, value=(255, 255, 255)
        )
        interpolation = cv2.INTER_AREA if side > self.input_size else cv2.INTER_CUBIC
        resized = cv2.resize(square, (self.input_size, self.input_size),
                             interpolation=interpolation)
        return resized.astype(np.float32)

    def predict(self, frames: list[np.ndarray]) -> np.ndarray:
        """Return scores with shape (len(frames), number_of_tags)."""
        scores = []
        for frame in frames:
            batch = np.expand_dims(self.preprocess(frame), 0)
            output = self.session.run(None, {self.input_name: batch})[0]
            scores.append(output[0])
        return np.array(scores, dtype=np.float32)

    def select_tags(self, scores: np.ndarray,
                    settings: AutoTagSettings) -> list[TagResult]:
        """Pick the tags that pass the threshold in enough frames."""
        if scores.size == 0:
            return []

        n_frames = scores.shape[0]
        min_hits = max(1, math.ceil(n_frames * settings.min_frame_ratio))
        max_scores = scores.max(axis=0)
        results: list[TagResult] = []

        def collect(category: int, threshold: float):
            mask = self.tag_categories_arr == category
            hits = (scores[:, mask] >= threshold).sum(axis=0)
            indices = np.nonzero(mask)[0]
            for idx, hit in zip(indices, hits):
                if hit >= min_hits:
                    results.append(TagResult(
                        name=format_tag_name(self.tag_names[idx]),
                        category=category,
                        score=float(max_scores[idx]),
                        frame_hits=int(hit),
                    ))

        collect(CATEGORY_GENERAL, settings.general_threshold)
        if settings.include_characters:
            collect(CATEGORY_CHARACTER, settings.character_threshold)

        if settings.include_rating:
            # One rating per video: the one with the highest average score
            rating_idx = np.nonzero(self.tag_categories_arr == CATEGORY_RATING)[0]
            if len(rating_idx):
                means = scores[:, rating_idx].mean(axis=0)
                best = rating_idx[int(means.argmax())]
                results.append(TagResult(
                    name=f"rating:{self.tag_names[best]}",
                    category=CATEGORY_RATING,
                    score=float(means.max()),
                    frame_hits=n_frames,
                ))

        results.sort(key=lambda r: r.score, reverse=True)
        return results

    def tag_video(self, video_path: str,
                  settings: AutoTagSettings) -> list[TagResult]:
        frames = extract_frames(video_path, settings.frame_count,
                                settings=settings)
        if not frames:
            return []
        return self.select_tags(self.predict(frames), settings)
