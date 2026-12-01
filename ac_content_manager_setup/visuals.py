"""Gezeichnete Grafiken: Kopfbild und animierte Rennstrecke (Ladebalken). Keine Bilddateien."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF,
                           QRadialGradient)
from PySide6.QtWidgets import QWidget

ORANGE = QColor("#ffa24a")


BAR_HEIGHT = 170


class Backdrop(QWidget):
    """Foto als Hintergrund (füllt das Fenster) und dunkle Leiste unten."""

    def __init__(self, image_path=None):
        super().__init__()
        self.image = QImage(str(image_path)) if image_path else QImage()
        self.bar_height = BAR_HEIGHT
        self._key = None
        self._scene = QImage()
        self._blur = QImage()

    def _build(self):
        w, h = self.width(), self.height()
        key = (w, h, self.bar_height)
        if key == self._key or w < 2 or h < 2:
            return
        self._key = key
        scene = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
        scene.fill(QColor("#0b0e14"))
        if not self.image.isNull():
            scaled = self.image.scaled(w, h, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            q = QPainter(scene)
            q.drawImage(-int((scaled.width() - w) * 0.62), -int((scaled.height() - h) * 0.45), scaled)
            q.end()
        self._scene = scene
        # Weichzeichnen: stark verkleinern und wieder vergrößern
        small = scene.scaled(max(w // 18, 1), max(h // 18, 1), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        self._blur = small.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)

    def blurred(self):
        self._build()
        return self._blur

    def mousePressEvent(self, event):
        """Fenster ohne Rahmen: Ziehen an freier Fläche verschiebt es."""
        handle = self.window().windowHandle()
        if event.button() == Qt.LeftButton and handle and not self.window().isFullScreen():
            handle.startSystemMove()

    def paintEvent(self, _event):
        self._build()
        p = QPainter(self)
        p.drawImage(0, 0, self._scene)
        # Untere Leiste: durchsichtig, das Foto scheint unscharf durch
        top = self.height() - self.bar_height
        bar = QRectF(0, top, self.width(), self.bar_height)
        p.drawImage(bar, self._blur, bar)
        p.fillRect(bar, QColor(0, 0, 0, 105))
        p.fillRect(QRectF(0, top, self.width(), 1), QColor(255, 255, 255, 45))


class GlassCard(QWidget):
    """Milchglas-Karte: unscharfes Foto dahinter, leicht abgedunkelt und aufgehellt, runde Ecken."""

    def paintEvent(self, _event):
        bd = self.parentWidget()
        while bd is not None and not isinstance(bd, Backdrop):
            bd = bd.parentWidget()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        path = QPainterPath()
        path.addRoundedRect(rect, 22, 22)
        p.setClipPath(path)
        if bd is not None:
            pos = self.mapTo(bd, self.rect().topLeft())
            p.drawImage(QRectF(self.rect()), bd.blurred(), QRectF(pos.x(), pos.y(), self.width(), self.height()))
        p.fillPath(path, QColor(10, 14, 24, 105))
        p.fillPath(path, QColor(255, 255, 255, 24))
        p.setClipping(False)
        p.setPen(QPen(QColor(255, 255, 255, 70), 1))
        p.drawPath(path)


class Line(QWidget):
    """Dünner Fortschrittsstrich in Orange."""

    def __init__(self):
        super().__init__()
        self.value = 0.0
        self.setFixedHeight(4)

    def set_value(self, value):
        self.value = max(0.0, min(1.0, value))
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        y = self.height() // 2 - 1
        p.fillRect(0, y, self.width(), 2, QColor(255, 255, 255, 60))
        p.fillRect(0, y, int(self.width() * self.value), 2, ORANGE)


class Hero(QWidget):
    """Kopfbild: Abendhimmel, Berge, Straße, Auto, Titel."""

    def __init__(self, title, version):
        super().__init__()
        self.title, self.version = title, version
        self.setFixedHeight(128)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, w, h), 14, 14)
        p.setClipPath(clip)
        horizon = h * 0.74
        sky = QLinearGradient(0, 0, 0, horizon)
        sky.setColorAt(0, QColor("#1a2c4d"))
        sky.setColorAt(1, QColor("#e07a3f"))
        p.fillRect(QRectF(0, 0, w, horizon), sky)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 217, 160, 235))
        p.drawEllipse(QPointF(w * 0.76, horizon - 14), 34, 34)
        mountains = QPolygonF([QPointF(x * w, y * h) for x, y in
                               [(0, .74), (.12, .50), (.23, .66), (.36, .42), (.52, .70), (.65, .46),
                                (.80, .68), (1, .44), (1, .8), (0, .8)]])
        p.setBrush(QColor("#2c2433"))
        p.drawPolygon(mountains)
        p.setBrush(QColor("#17171c"))
        p.drawRect(QRectF(0, horizon, w, h - horizon))
        pen = QPen(QColor(255, 255, 255, 150), 2, Qt.CustomDashLine)
        pen.setDashPattern([8, 7])
        p.setPen(pen)
        p.drawLine(QPointF(0, horizon + (h - horizon) * 0.55), QPointF(w, horizon + (h - horizon) * 0.5))
        self._car(p, w * 0.58, horizon - 6)
        p.setPen(QColor("#ffffff"))
        font = QFont(self.font())
        font.setPixelSize(22)
        font.setBold(True)
        p.setFont(font)
        p.drawText(QRectF(20, 12, w - 40, 30), Qt.AlignLeft | Qt.AlignVCenter, self.title)
        font.setPixelSize(12)
        font.setBold(False)
        p.setFont(font)
        p.setPen(QColor(255, 255, 255, 215))
        p.drawText(QRectF(20, 12, w - 40, 30), Qt.AlignRight | Qt.AlignVCenter, f"Version {self.version}")

    @staticmethod
    def _car(p, x, y):
        s = 0.5
        body = QPainterPath()
        body.moveTo(x, y + 22 * s)
        body.lineTo(x + 10 * s, y + 8 * s)
        body.quadTo(x + 40 * s, y - 4 * s, x + 90 * s, y + 4 * s)
        body.lineTo(x + 130 * s, y + 10 * s)
        body.lineTo(x + 160 * s, y + 20 * s)
        body.lineTo(x + 160 * s, y + 30 * s)
        body.lineTo(x, y + 30 * s)
        body.closeSubpath()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#c4261d"))
        p.drawPath(body)
        win = QPainterPath()
        win.moveTo(x + 40 * s, y + 6 * s)
        win.quadTo(x + 70 * s, y - 8 * s, x + 110 * s, y + 8 * s)
        win.closeSubpath()
        p.setBrush(QColor("#1a2030"))
        p.drawPath(win)
        p.setBrush(QColor("#111"))
        for cx in (34, 130):
            p.drawEllipse(QPointF(x + cx * s, y + 31 * s), 11 * s, 11 * s)


class Track(QWidget):
    """Rennstrecke als Ladebalken. Das Auto fährt zum Ziel-Fortschritt (0 bis 1) und
    gleitet dabei weich. Zeigt es keinen echten Prozentwert, schleicht das Ziel von selbst weiter."""

    moved = Signal(float)

    def __init__(self):
        super().__init__()
        self.setMinimumSize(250, 150)
        self.target = 0.0
        self.shown = 0.0
        self.label = ""
        self.phase = 0.0
        path = QPainterPath(QPointF(60, 150))
        path.quadTo(QPointF(20, 100), QPointF(70, 70))
        path.quadTo(QPointF(120, 40), QPointF(150, 60))
        path.quadTo(QPointF(190, 90), QPointF(230, 50))
        path.quadTo(QPointF(280, 40), QPointF(270, 110))
        path.quadTo(QPointF(260, 170), QPointF(200, 170))
        path.quadTo(QPointF(130, 190), QPointF(60, 150))
        self.path = path
        self.points = [path.pointAtPercent(i / 240) for i in range(241)]
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    def start(self):
        self.timer.start(33)

    def stop(self):
        self.timer.stop()

    def reset(self):
        self.target = self.shown = 0.0
        self.update()

    def set_target(self, value, label=None):
        self.target = max(0.0, min(1.0, value))
        if label is not None:
            self.label = label

    def _tick(self):
        self.phase += 0.12
        self.shown += (self.target - self.shown) * 0.06
        if abs(self.target - self.shown) < 0.0005:
            self.shown = self.target
        self.moved.emit(self.shown)
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        scale = min(self.width() / 300, self.height() / 200)
        p.translate((self.width() - 300 * scale) / 2, (self.height() - 200 * scale) / 2)
        p.scale(scale, scale)
        base = QPen(QColor("#2c3a58"), 15, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        p.setPen(base)
        p.setBrush(Qt.NoBrush)
        p.drawPath(self.path)
        n = int(self.shown * 240)
        if n > 0:
            p.setPen(QPen(ORANGE, 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPolyline(QPolygonF(self.points[:n + 1]))
        # Start/Ziel
        s = self.points[0]
        p.setPen(QPen(QColor("#ffffff"), 3))
        p.drawLine(QPointF(s.x() - 9, s.y() - 3), QPointF(s.x() + 9, s.y() + 3))
        # Auto (leuchtender Punkt)
        pos = self.points[min(n, 240)]
        glow = 11 + 3 * math.sin(self.phase)
        g = QRadialGradient(pos, glow + 6)
        g.setColorAt(0, QColor(255, 162, 74, 200))
        g.setColorAt(1, QColor(255, 162, 74, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(pos, glow + 6, glow + 6)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(pos, 7, 7)
        if self.label:
            font = QFont(self.font())
            font.setPixelSize(12)
            p.setFont(font)
            p.setPen(QColor(255, 255, 255, 180))
            p.drawText(QRectF(70, 105, 160, 20), Qt.AlignCenter, self.label)
