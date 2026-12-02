"""Worker thread and settings dialog for image-based (WD14) auto-tagging."""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QGroupBox, QComboBox,
    QSpinBox, QDoubleSpinBox, QCheckBox, QLabel, QPushButton
)
from PyQt6.QtCore import QThread, pyqtSignal

from ..auto_tagger import (
    AutoTagSettings, MODELS, WD14Tagger, download_model, get_model_dir,
    is_model_downloaded
)
from ..database import Database


class AutoTagWorker(QThread):
    """Downloads the model if needed, then tags each video in the background.

    Database writes are left to the main thread (via video_tagged), because
    the SQLite connection belongs to it.
    """

    status = pyqtSignal(str)
    progress = pyqtSignal(int, int)          # current, total
    video_tagged = pyqtSignal(int, object)   # video_id, list[TagResult]
    video_failed = pyqtSignal(int, str)      # video_id, error message
    failed = pyqtSignal(str)                 # fatal error (model could not load)

    def __init__(self, videos: list[tuple[int, str]], settings: AutoTagSettings):
        super().__init__()
        self.videos = videos
        self.settings = settings

    def run(self):
        try:
            if not is_model_downloaded(self.settings.model):
                self.status.emit(f"Downloading {self.settings.model}...")

                def on_progress(filename: str, done: int, total: int):
                    mb = done / (1024 * 1024)
                    if total:
                        self.status.emit(
                            f"Downloading {filename}: {mb:.0f} / "
                            f"{total / (1024 * 1024):.0f} MB")
                        self.progress.emit(done // 1024, total // 1024)
                    else:
                        self.status.emit(f"Downloading {filename}: {mb:.0f} MB")

                download_model(self.settings.model, on_progress,
                               self.isInterruptionRequested)

            self.status.emit(f"Loading {self.settings.model}...")
            tagger = WD14Tagger(get_model_dir(self.settings.model))
        except InterruptedError:
            return
        except Exception as e:
            self.failed.emit(str(e))
            return

        total = len(self.videos)
        for i, (video_id, path) in enumerate(self.videos):
            if self.isInterruptionRequested():
                return
            self.progress.emit(i, total)
            self.status.emit(f"Tagging ({i + 1}/{total})...")
            try:
                results = tagger.tag_video(path, self.settings)
                if results:
                    self.video_tagged.emit(video_id, results)
                else:
                    self.video_failed.emit(video_id, "No frames could be read")
            except Exception as e:
                self.video_failed.emit(video_id, str(e))
        self.progress.emit(total, total)


class AutoTagSettingsDialog(QDialog):
    """Settings for image-based auto-tagging."""

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Image Tagger Settings")
        self.setMinimumWidth(460)
        self._setup_ui()
        self._load(db.get_auto_tag_settings())

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        model_group = QGroupBox("Model")
        model_form = QFormLayout(model_group)
        self.model_combo = QComboBox()
        self.model_combo.addItems(list(MODELS.keys()))
        self.model_combo.currentTextChanged.connect(self._update_model_status)
        model_form.addRow("Tagger:", self.model_combo)
        self.model_status = QLabel()
        self.model_status.setWordWrap(True)
        model_form.addRow("", self.model_status)
        layout.addWidget(model_group)

        sample_group = QGroupBox("Frame sampling")
        sample_form = QFormLayout(sample_group)
        self.frames_spin = QSpinBox()
        self.frames_spin.setRange(1, 100)
        self.frames_spin.setToolTip(
            "Number of frames taken at even intervals across the video")
        sample_form.addRow("Frames per video:", self.frames_spin)
        self.ratio_spin = QDoubleSpinBox()
        self.ratio_spin.setRange(0.0, 1.0)
        self.ratio_spin.setSingleStep(0.05)
        self.ratio_spin.setDecimals(2)
        self.ratio_spin.setToolTip(
            "A tag is kept only if it is detected in at least this share of "
            "the frames (0 = any single frame is enough)")
        sample_form.addRow("Min. share of frames:", self.ratio_spin)
        layout.addWidget(sample_group)

        thresh_group = QGroupBox("Thresholds")
        thresh_form = QFormLayout(thresh_group)
        self.general_spin = QDoubleSpinBox()
        self.general_spin.setRange(0.05, 1.0)
        self.general_spin.setSingleStep(0.05)
        self.general_spin.setDecimals(2)
        thresh_form.addRow("General tags:", self.general_spin)
        self.character_spin = QDoubleSpinBox()
        self.character_spin.setRange(0.05, 1.0)
        self.character_spin.setSingleStep(0.05)
        self.character_spin.setDecimals(2)
        thresh_form.addRow("Character tags:", self.character_spin)
        self.characters_check = QCheckBox("Add character tags")
        thresh_form.addRow("", self.characters_check)
        self.rating_check = QCheckBox("Add rating tag (rating:general etc.)")
        thresh_form.addRow("", self.rating_check)
        layout.addWidget(thresh_group)

        buttons = QHBoxLayout()
        reset_btn = QPushButton("Defaults")
        reset_btn.clicked.connect(lambda: self._load(AutoTagSettings()))
        buttons.addWidget(reset_btn)
        buttons.addStretch()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self._save)
        buttons.addWidget(save_btn)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(cancel_btn)
        layout.addLayout(buttons)

    def _load(self, s: AutoTagSettings):
        self.model_combo.setCurrentText(s.model)
        self.frames_spin.setValue(s.frame_count)
        self.ratio_spin.setValue(s.min_frame_ratio)
        self.general_spin.setValue(s.general_threshold)
        self.character_spin.setValue(s.character_threshold)
        self.characters_check.setChecked(s.include_characters)
        self.rating_check.setChecked(s.include_rating)
        self._update_model_status(s.model)

    def _update_model_status(self, model: str):
        if is_model_downloaded(model):
            self.model_status.setText(f"Downloaded: {get_model_dir(model)}")
        else:
            self.model_status.setText(
                "Not downloaded yet. It will be downloaded from Hugging Face "
                "the first time you run the tagger (about 300 MB–1.2 GB).")

    def settings(self) -> AutoTagSettings:
        return AutoTagSettings(
            model=self.model_combo.currentText(),
            frame_count=self.frames_spin.value(),
            general_threshold=self.general_spin.value(),
            character_threshold=self.character_spin.value(),
            min_frame_ratio=self.ratio_spin.value(),
            include_characters=self.characters_check.isChecked(),
            include_rating=self.rating_check.isChecked(),
        )

    def _save(self):
        self.db.save_auto_tag_settings(self.settings())
        self.accept()
