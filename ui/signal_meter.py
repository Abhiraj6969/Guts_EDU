"""Decoded audio energy for the classroom. Never retains samples."""

import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtMultimedia import QAudioBufferOutput, QAudioFormat, QMediaPlayer
from PySide6.QtWidgets import QProgressBar


def energy(samples):
    if not samples.size:
        return 0.0
    a = samples.astype(np.float32, copy=False)
    return min(1.0, float(np.sqrt(np.mean(a * a))) * 5)


class Meter(QProgressBar):
    def __init__(self, window):
        super().__init__()
        self.room = window
        self.setRange(0, 100)
        self.setFixedWidth(112)
        self.setFixedHeight(9)
        self.setTextVisible(False)
        self.setAccessibleName("Decoded speech level")
        self.setValue(0)
        self.level = 0.0
        self.peak = 0.0
        self.tap = QAudioBufferOutput(self)
        self.tap.audioBufferReceived.connect(self.receive, Qt.QueuedConnection)
        window.tts.player.setAudioBufferOutput(self.tap)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_level)
        window.tts.player.playbackStateChanged.connect(self.state)

    def state(self, state):
        if state == QMediaPlayer.PlayingState:
            self.timer.start(50)
        else:
            self.timer.stop()
            self.level = self.peak = 0.0
            self.setValue(0)

    def receive(self, b):
        if not b.isValid() or not self.timer.isActive() or self.room.tts.muted:
            return
        fmt = b.format().sampleFormat()
        types = {
            QAudioFormat.Int16: (np.int16, 32768.0),
            QAudioFormat.Float: (np.float32, 1.0),
            QAudioFormat.Int32: (np.int32, 2147483648.0),
        }
        if fmt not in types:
            return
        dtype, scale = types[fmt]
        values = np.frombuffer(b.constData(), dtype=dtype, count=b.sampleCount())[:2048]
        self.peak = max(self.peak, energy(values.astype(np.float32) / scale))

    def update_level(self):
        if self.room.tts.muted or self.room.isMinimized():
            self.peak = self.level = 0.0
        self.level += (self.peak - self.level) * (0.75 if self.peak > self.level else 0.35)
        self.peak = 0.0
        self.setValue(round(self.level * 100))
