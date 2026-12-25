# 📌 SofiaIME 本体UI（常駐型の変換候補ウィンドウ）
# 💡 読みを打つと漢字・かな・顔文字・絵文字が候補に並び、Enterで元のアプリへ確定する

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMenu, QMessageBox, QPushButton, QSpinBox,
    QSystemTrayIcon, QVBoxLayout, QWidget,
)

import win32
from core import (
    APP_NAME, HOTKEY_PRESETS, VERSION, Candidate, Engine, Store,
    normalize_reading, parse_hotkey, user_data_dir,
)

HOTKEY_ID = 1
MODES = [("convert", "変換"), ("kaomoji", "顔文字"), ("emoji", "絵文字"),
         ("favorite", "★ お気に入り"), ("history", "履歴")]


def resource_dir() -> Path:
    # 💡 同梱データの場所（PyInstallerのonefile展開先にも対応）
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base)
    return Path(__file__).resolve().parent


def make_icon() -> QIcon:
    # 💡 アイコン画像があれば使い、無ければ描いて作る
    for name in ("sofiaime.png", "sofiaime.ico"):
        path = resource_dir() / "assets" / name
        if path.exists():
            return QIcon(str(path))
    pixmap = QPixmap(64, 64)
    pixmap.fill(QColor("#5b5bd6"))
    painter = QPainter(pixmap)
    painter.setPen(QColor("white"))
    font = QFont()
    font.setPixelSize(34)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "あ")
    painter.end()
    return QIcon(pixmap)


class SettingsDialog(QDialog):
    # 📌 設定画面（ホットキー・自動起動・貼り付け動作）

    def __init__(self, parent: "Palette"):
        super().__init__(parent)
        self.palette = parent
        self.setWindowTitle(f"{APP_NAME} 設定")
        layout = QFormLayout(self)

        self.hotkey = QComboBox()
        self.hotkey.setEditable(True)
        self.hotkey.addItems(HOTKEY_PRESETS)
        self.hotkey.setCurrentText(parent.store.settings["hotkey"])
        layout.addRow("呼び出しホットキー", self.hotkey)
        hint = QLabel("例: ctrl+alt+space / ctrl+shift+k / ctrl+;")
        hint.setStyleSheet("color: gray;")
        layout.addRow("", hint)

        self.autostart = QCheckBox("Windows起動時に自動で起動する")
        self.autostart.setChecked(bool(parent.store.settings["autostart"]))
        self.autostart.setEnabled(win32.IS_WINDOWS)
        layout.addRow("自動起動", self.autostart)

        self.restore_clipboard = QCheckBox("貼り付け後に元のクリップボードへ戻す")
        self.restore_clipboard.setChecked(
            bool(parent.store.settings["restore_clipboard"]))
        layout.addRow("クリップボード", self.restore_clipboard)

        self.delay = QSpinBox()
        self.delay.setRange(0, 2000)
        self.delay.setSuffix(" ms")
        self.delay.setValue(int(parent.store.settings["paste_delay_ms"]))
        layout.addRow("貼り付けまでの待ち", self.delay)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def apply(self) -> None:
        settings = self.palette.store.settings
        settings["hotkey"] = self.hotkey.currentText().strip().lower()
        settings["autostart"] = self.autostart.isChecked()
        settings["restore_clipboard"] = self.restore_clipboard.isChecked()
        settings["paste_delay_ms"] = self.delay.value()
        self.palette.store.save_settings()
        win32.set_autostart(settings["autostart"])
        self.palette.register_hotkey()


class AddItemDialog(QDialog):
    # 📌 顔文字・絵文字の追加画面

    def __init__(self, parent: "Palette", kind: str):
        super().__init__(parent)
        self.kind = kind
        label = "顔文字" if kind == "kaomoji" else "絵文字"
        self.setWindowTitle(f"{label}を追加")
        layout = QFormLayout(self)
        self.text = QLineEdit()
        self.reading = QLineEdit()
        self.category = QComboBox()
        self.category.setEditable(True)
        self.category.addItems(parent.engine.categories(kind))
        layout.addRow(label, self.text)
        layout.addRow("読み", self.reading)
        layout.addRow("カテゴリ", self.category)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)


class Palette(QWidget):
    # 📌 変換候補ウィンドウ（IMEの候補表示に寄せた見た目と操作）

    def __init__(self, store: Store, engine: Engine):
        super().__init__()
        self.store = store
        self.engine = engine
        self.mode = str(store.settings.get("mode", "convert"))
        if self.mode not in dict(MODES):
            self.mode = "convert"
        self.target_hwnd = 0
        self._candidates: list[Candidate] = []

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(make_icon())
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool)
        self.resize(int(store.settings["window_width"]),
                    int(store.settings["window_height"]))
        self.setStyleSheet(
            "QWidget { background: #2b2b3a; color: #f0f0f5; }"
            "QLineEdit { background: #1e1e2a; border: 1px solid #5b5bd6;"
            " border-radius: 6px; padding: 8px; font-size: 18px; }"
            "QListWidget { background: #23232f; border: 1px solid #44445c;"
            " border-radius: 6px; font-size: 16px; }"
            "QListWidget::item { padding: 6px 8px; }"
            "QListWidget::item:selected { background: #5b5bd6; color: white; }"
            "QPushButton { background: #3a3a4f; border: 1px solid #55556e;"
            " border-radius: 6px; padding: 6px 10px; }"
            "QPushButton:checked { background: #5b5bd6; color: white; }"
            "QComboBox { background: #23232f; border: 1px solid #44445c;"
            " border-radius: 6px; padding: 5px; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # 📌 モード切替（変換・顔文字・絵文字・お気に入り・履歴）
        mode_row = QHBoxLayout()
        self.mode_buttons: dict[str, QPushButton] = {}
        for mode, label in MODES:
            button = QPushButton(label)
            button.setCheckable(True)
            button.clicked.connect(lambda _=False, m=mode: self.set_mode(m))
            self.mode_buttons[mode] = button
            mode_row.addWidget(button)
        layout.addLayout(mode_row)

        # 📌 読み入力（IMEの未確定文字列に相当）
        self.input = QLineEdit()
        self.input.setPlaceholderText("読みを入力（例: わらい / warai / きょう）")
        font = QFont()
        font.setFamilies(["Yu Gothic UI", "Meiryo", "Segoe UI Emoji",
                          "Noto Sans CJK JP", "sans-serif"])
        font.setPointSize(14)
        self.input.setFont(font)
        self.input.textChanged.connect(self.refresh)
        self.input.installEventFilter(self)
        layout.addWidget(self.input)

        # 📌 カテゴリ選択（顔文字・絵文字モードで表示）
        self.category = QComboBox()
        self.category.currentTextChanged.connect(self.refresh)
        layout.addWidget(self.category)

        # 📌 候補一覧
        self.list = QListWidget()
        self.list.setFont(font)
        self.list.itemDoubleClicked.connect(lambda _item: self.confirm())
        self.list.installEventFilter(self)
        layout.addWidget(self.list, stretch=1)

        # 📌 下部操作
        bottom = QHBoxLayout()
        self.status = QLabel("")
        self.status.setStyleSheet("color: #b8b8cc;")
        bottom.addWidget(self.status, stretch=1)
        self.favorite_button = QPushButton("★ お気に入り")
        self.favorite_button.clicked.connect(self.toggle_favorite)
        bottom.addWidget(self.favorite_button)
        add_button = QPushButton("＋ 追加")
        add_button.clicked.connect(self.add_item)
        bottom.addWidget(add_button)
        settings_button = QPushButton("設定")
        settings_button.clicked.connect(self.open_settings)
        bottom.addWidget(settings_button)
        layout.addLayout(bottom)

        hint = QLabel("Space: 次候補 / ↑↓: 選択 / 1〜9: 番号で確定 / "
                      "Enter: 確定 / Esc: 閉じる / Tab: モード切替")
        hint.setStyleSheet("color: #8a8aa3; font-size: 11px;")
        layout.addWidget(hint)

        self.set_mode(self.mode, focus=False)
        self.register_hotkey()

    # 📌 グローバルホットキー
    def register_hotkey(self) -> bool:
        spec = str(self.store.settings["hotkey"])
        parsed = parse_hotkey(spec)
        if not win32.IS_WINDOWS:
            return False
        win32.unregister_hotkey(int(self.winId()), HOTKEY_ID)
        if parsed is None:
            self.status.setText(f"ホットキーの表記が不正です: {spec}")
            return False
        mods, vk = parsed
        ok = win32.register_hotkey(int(self.winId()), HOTKEY_ID, mods, vk)
        if not ok:
            self.status.setText(f"ホットキー {spec} を登録できませんでした"
                                "（他のソフトと競合している可能性があります）")
        return ok

    def nativeEvent(self, event_type, message):  # noqa: N802 - Qtの命名
        # 💡 WM_HOTKEYを受けて表示・非表示を切り替える
        if win32.IS_WINDOWS and event_type == b"windows_generic_MSG":
            try:
                import ctypes
                from ctypes import wintypes

                msg = wintypes.MSG.from_address(int(message))
                if msg.message == win32.WM_HOTKEY and msg.wParam == HOTKEY_ID:
                    self.toggle()
                    return True, 0
            except Exception:
                pass
        return super().nativeEvent(event_type, message)

    def toggle(self) -> None:
        if self.isVisible():
            self.hide()
        else:
            self.show_palette()

    def show_palette(self) -> None:
        # 💡 元のアプリを覚えてから候補ウィンドウを出す
        hwnd = win32.foreground_window()
        if hwnd and hwnd != int(self.winId()):
            self.target_hwnd = hwnd
        self._move_near_cursor()
        self.show()
        self.raise_()
        self.activateWindow()
        self.input.setFocus()
        self.input.selectAll()
        self.refresh()

    def _move_near_cursor(self) -> None:
        pos = win32.cursor_pos()
        screen = QApplication.primaryScreen()
        if pos is None or screen is None:
            return
        area = screen.availableGeometry()
        x = min(max(pos[0] - 80, area.left()), area.right() - self.width())
        y = pos[1] + 24
        if y + self.height() > area.bottom():
            y = max(area.top(), pos[1] - self.height() - 24)
        self.move(x, y)

    # 📌 モードと候補表示
    def set_mode(self, mode: str, focus: bool = True) -> None:
        self.mode = mode
        self.store.settings["mode"] = mode
        for name, button in self.mode_buttons.items():
            button.setChecked(name == mode)
        show_category = mode in ("kaomoji", "emoji")
        self.category.setVisible(show_category)
        if show_category:
            current = self.category.currentText()
            self.category.blockSignals(True)
            self.category.clear()
            self.category.addItem("すべて")
            self.category.addItems(self.engine.categories(mode))
            index = self.category.findText(current)
            self.category.setCurrentIndex(index if index >= 0 else 0)
            self.category.blockSignals(False)
        # 💡 顔文字・絵文字は格子状、変換は縦一覧
        if mode in ("kaomoji", "emoji"):
            self.list.setViewMode(QListWidget.ViewMode.IconMode)
            self.list.setFlow(QListWidget.Flow.LeftToRight)
            self.list.setWrapping(True)
            self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
            self.list.setSpacing(4)
        else:
            self.list.setViewMode(QListWidget.ViewMode.ListMode)
            self.list.setFlow(QListWidget.Flow.TopToBottom)
            self.list.setWrapping(False)
            self.list.setSpacing(0)
        self.refresh()
        if focus:
            self.input.setFocus()

    def refresh(self) -> None:
        query = self.input.text()
        reading = normalize_reading(query)
        self.list.clear()
        self._candidates = []

        if self.mode == "convert":
            self._candidates = self.engine.candidates(query, "convert")
            for idx, cand in enumerate(self._candidates):
                number = f"{idx + 1}. " if idx < 9 else "    "
                item = QListWidgetItem(
                    f"{number}{cand.text}    [{cand.kind_label}]")
                item.setData(Qt.ItemDataRole.UserRole, cand.text)
                self.list.addItem(item)
            self.status.setText(
                f"読み: {reading}" if reading else "読みを入力してください")
        elif self.mode in ("kaomoji", "emoji"):
            if reading:
                items = self.engine.search_items(self.mode, query)
            else:
                items = self.engine.items_in_category(
                    self.mode, self.category.currentText())
            for entry in items:
                item = QListWidgetItem(entry.text)
                item.setData(Qt.ItemDataRole.UserRole, entry.text)
                item.setToolTip(
                    f"{entry.name or entry.category}（{entry.reading}）")
                self.list.addItem(item)
            label = "顔文字" if self.mode == "kaomoji" else "絵文字"
            self.status.setText(f"{label} {len(items)}件")
        else:
            values = (self.store.favorites if self.mode == "favorite"
                      else self.store.history)
            if reading:
                values = [v for v in values if reading in v]
            for value in values:
                item = QListWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, value)
                self.list.addItem(item)
            label = "お気に入り" if self.mode == "favorite" else "履歴"
            self.status.setText(f"{label} {len(values)}件")

        if self.list.count():
            self.list.setCurrentRow(0)

    def selected_text(self) -> str:
        item = self.list.currentItem()
        if item is not None:
            return str(item.data(Qt.ItemDataRole.UserRole) or "")
        # 💡 候補が無いときは読みそのものを確定する
        return normalize_reading(self.input.text())

    def move_selection(self, delta: int) -> None:
        count = self.list.count()
        if not count:
            return
        row = self.list.currentRow()
        self.list.setCurrentRow((row + delta) % count)

    # 📌 キー操作（IMEの候補選択に寄せる）
    def eventFilter(self, obj, event):  # noqa: N802 - Qtの命名
        if event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if key == Qt.Key.Key_Escape:
                self.hide()
                return True
            if key == Qt.Key.Key_Tab:
                modes = [m for m, _ in MODES]
                self.set_mode(modes[(modes.index(self.mode) + 1) % len(modes)])
                return True
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.confirm()
                return True
            if obj is self.input:
                if key == Qt.Key.Key_Down:
                    self.move_selection(1)
                    return True
                if key == Qt.Key.Key_Up:
                    self.move_selection(-1)
                    return True
                if key == Qt.Key.Key_Space and self.mode == "convert" \
                        and self.input.text():
                    # 💡 Spaceで次候補、Shift+Spaceで前候補
                    if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                        self.move_selection(-1)
                    else:
                        self.move_selection(1)
                    return True
                if Qt.Key.Key_1 <= key <= Qt.Key.Key_9 \
                        and self.list.count() and self.input.text():
                    row = key - Qt.Key.Key_1
                    if row < self.list.count():
                        self.list.setCurrentRow(row)
                        self.confirm()
                        return True
                if key == Qt.Key.Key_D \
                        and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                    self.toggle_favorite()
                    return True
        return super().eventFilter(obj, event)

    # 📌 確定して元のアプリへ入力する
    def confirm(self) -> None:
        text = self.selected_text()
        if not text:
            return
        self.store.add_history(text)
        clipboard = QApplication.clipboard()
        old_text = clipboard.text() if self.store.settings[
            "restore_clipboard"] else None
        clipboard.setText(text)
        self.hide()
        if not win32.IS_WINDOWS:
            self.status.setText(f"コピーしました: {text}")
            return
        delay = int(self.store.settings["paste_delay_ms"])
        target = self.target_hwnd

        def paste() -> None:
            win32.restore_foreground(target)
            QTimer.singleShot(60, win32.send_ctrl_v)
            if old_text is not None:
                QTimer.singleShot(
                    600, lambda: QApplication.clipboard().setText(old_text))

        QTimer.singleShot(max(delay, 30), paste)

    def toggle_favorite(self) -> None:
        text = self.selected_text()
        if not text:
            return
        added = self.store.toggle_favorite(text)
        self.status.setText(
            f"お気に入りに{'追加' if added else 'から削除'}しました: {text}")
        if self.mode == "favorite":
            self.refresh()

    def add_item(self) -> None:
        kind = self.mode if self.mode in ("kaomoji", "emoji") else "kaomoji"
        dialog = AddItemDialog(self, kind)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        text = dialog.text.text().strip()
        if not text:
            return
        path = self.store.directory / f"user_{kind}.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            items = data.get("items", [])
        except (OSError, json.JSONDecodeError):
            items = []
        items.append({
            "text": text,
            "category": dialog.category.currentText().strip() or "ユーザー",
            "reading": dialog.reading.text().strip(),
            "keywords": "",
        })
        path.write_text(json.dumps({"version": 1, "items": items},
                                   ensure_ascii=False, indent=1),
                        encoding="utf-8")
        self.engine.reload()
        self.set_mode(kind)
        self.status.setText(f"追加しました: {text}")

    def open_settings(self) -> None:
        dialog = SettingsDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            dialog.apply()
            self.status.setText("設定を保存しました")

    def closeEvent(self, event):  # noqa: N802 - Qtの命名
        # 💡 閉じても常駐を続け、終了はトレイメニューから行う
        event.ignore()
        self.hide()


def build_tray(app: QApplication, palette: Palette) -> QSystemTrayIcon:
    # 📌 トレイ常駐メニュー
    tray = QSystemTrayIcon(make_icon(), app)
    tray.setToolTip(f"{APP_NAME}（仮名称）v{VERSION}")
    menu = QMenu()
    show_action = QAction("候補ウィンドウを表示", menu)
    show_action.triggered.connect(palette.show_palette)
    menu.addAction(show_action)
    settings_action = QAction("設定", menu)
    settings_action.triggered.connect(palette.open_settings)
    menu.addAction(settings_action)
    autostart_action = QAction("自動起動", menu)
    autostart_action.setCheckable(True)
    autostart_action.setChecked(bool(palette.store.settings["autostart"]))
    autostart_action.setEnabled(win32.IS_WINDOWS)

    def toggle_autostart(checked: bool) -> None:
        palette.store.settings["autostart"] = checked
        palette.store.save_settings()
        win32.set_autostart(checked)

    autostart_action.toggled.connect(toggle_autostart)
    menu.addAction(autostart_action)
    menu.addSeparator()
    quit_action = QAction("終了", menu)
    quit_action.triggered.connect(app.quit)
    menu.addAction(quit_action)
    tray.setContextMenu(menu)
    tray.activated.connect(
        lambda reason: palette.toggle()
        if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
    tray.show()
    return tray


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog=APP_NAME)
    parser.add_argument("--show", action="store_true",
                        help="起動直後に候補ウィンドウを表示する")
    parser.add_argument("--reading", default="", help="初期の読み")
    parser.add_argument("--mode", default="", help="初期モード")
    parser.add_argument("--screenshot", default="",
                        help="候補ウィンドウを画像へ保存して終了する")
    args = parser.parse_args(argv)

    if not win32.acquire_single_instance() and not args.screenshot:
        return 0

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)

    store = Store(user_data_dir())
    engine = Engine(resource_dir() / "data", store.directory)
    palette = Palette(store, engine)
    tray = build_tray(app, palette)  # noqa: F841 - 常駐のため保持する

    if args.mode in dict(MODES):
        palette.set_mode(args.mode, focus=False)
    if args.reading:
        palette.input.setText(args.reading)
    if args.screenshot:
        palette.show()
        palette.refresh()
        app.processEvents()
        palette.grab().save(args.screenshot)
        return 0
    if args.show or not win32.IS_WINDOWS:
        palette.show_palette()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
