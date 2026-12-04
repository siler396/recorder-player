# -*- coding: utf-8 -*-
"""
录音播放器 - Android / 桌面通用
自动扫描 Music、Recordings、Download 目录下的录音文件，
支持自动连播、随机播放、进度拖动、音量调节、上一首/下一首。
"""

import os
import random
from kivy.app import App
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.togglebutton import ToggleButton
from kivy.utils import platform
from kivy.core.text import LabelBase

# 注册中文字体：Kivy 默认字体不支持中文，会显示成方框。
# 用 Android 系统自带的思源黑体（所有中文安卓机都有），不占 APK 体积。
def _pick_cjk_font():
    # Android 系统字体候选路径（覆盖各大厂商）
    candidates = (
        '/system/fonts/NotoSansCJK-Regular.ttc',
        '/system/fonts/NotoSansCJKsc-Regular.otf',
        '/system/fonts/NotoSansCJKsc-Regular.ttc',
        '/system/fonts/SourceHanSansSC-Regular.otf',
        '/system/fonts/DroidSansFallback.ttf',
        '/system/fonts/DroidSansFallbackFull.ttf',
    )
    for p in candidates:
        if os.path.exists(p):
            return p
    # 桌面环境用项目目录里的字体
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'NotoSansCJKsc-Regular.otf')
    if os.path.exists(local):
        return local
    return None

_font = _pick_cjk_font()
if _font:
    LabelBase.register(name='Roboto', fn_regular=_font)

AUDIO_EXTS = ('.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac', '.wma', '.amr')
# 常见录音存放目录，尽量覆盖各种手机
SCAN_DIRS = ('Music', 'Recordings', 'Recording', 'Download', 'Downloads',
             'Sounds', 'Ringtones', '录音', 'Recordings/Call',
             'Music/Recordings', 'Documents')


def fmt_time(sec):
    sec = int(sec or 0)
    return '%02d:%02d' % (sec // 60, sec % 60)


class FileButton(Button):
    """列表中的单个文件按钮，点击即播放该文件。"""
    def __init__(self, path, app, **kwargs):
        self.path = path
        self.app = app
        super().__init__(text=os.path.basename(path), size_hint_y=None, height='44dp', **kwargs)
        self.bind(on_press=self._on_press)

    def _on_press(self, instance):
        self.app.play_file(self.path)


class RecorderPlayerApp(App):
    title = '录音播放器'

    def build(self):
        self.sound = None                # 当前 Sound 对象
        self.playlist = []               # 文件路径列表
        self.current_index = -1
        self.shuffle = False
        self._dragging = False

        root = BoxLayout(orientation='vertical', padding='12dp', spacing='8dp')

        self.title_lbl = Label(text='录音播放器', size_hint=(1, 0.07), font_size='20sp', bold=True)
        root.add_widget(self.title_lbl)

        self.now_lbl = Label(text='未选择文件', size_hint=(1, 0.09), font_size='15sp')
        root.add_widget(self.now_lbl)

        # 进度条 + 时间
        prog_box = BoxLayout(orientation='horizontal', size_hint=(1, 0.08), spacing='6dp')
        self.time_cur = Label(text='00:00', size_hint=(0.16, 1), font_size='12sp')
        self.progress = Slider(min=0, max=1, value=0, size_hint=(0.68, 1))
        self.time_tot = Label(text='00:00', size_hint=(0.16, 1), font_size='12sp')
        self.progress.bind(on_touch_down=self._on_seek_start,
                           on_touch_up=self._on_seek_end,
                           value=self._on_progress)
        prog_box.add_widget(self.time_cur)
        prog_box.add_widget(self.progress)
        prog_box.add_widget(self.time_tot)
        root.add_widget(prog_box)

        # 控制按钮行
        ctrl = BoxLayout(orientation='horizontal', size_hint=(1, 0.1), spacing='6dp')
        btn_prev = Button(text='上一首')
        btn_prev.bind(on_press=self.prev)
        btn_play = Button(text='播放/暂停')
        btn_play.bind(on_press=self.toggle_play)
        btn_next = Button(text='下一首')
        btn_next.bind(on_press=self.next)
        self.shuffle_btn = ToggleButton(text='随机 关')
        self.shuffle_btn.bind(on_press=self.toggle_shuffle)
        for b in (btn_prev, btn_play, btn_next, self.shuffle_btn):
            ctrl.add_widget(b)
        root.add_widget(ctrl)

        # 音量
        vol_box = BoxLayout(orientation='horizontal', size_hint=(1, 0.07), spacing='6dp')
        vol_box.add_widget(Label(text='音量', size_hint=(0.16, 1), font_size='13sp'))
        self.volume = Slider(min=0, max=1, value=0.8, size_hint=(0.84, 1))
        self.volume.bind(value=self._on_volume)
        vol_box.add_widget(self.volume)
        root.add_widget(vol_box)

        # 文件列表
        self.status_lbl = Label(text='正在扫描...', size_hint=(1, 0.06), font_size='12sp')
        root.add_widget(self.status_lbl)
        self.list_layout = GridLayout(cols=1, size_hint_y=None, spacing='4dp')
        self.list_layout.bind(minimum_height=self.list_layout.setter('height'))
        scroll = ScrollView(size_hint=(1, 1))
        scroll.add_widget(self.list_layout)
        root.add_widget(scroll)

        # 扫描：Android 上等权限回调后再扫，桌面直接扫
        if platform == 'android':
            Clock.schedule_once(lambda dt: self.scan_files(), 1.5)  # 兜底扫描
            self._request_permissions()
        else:
            Clock.schedule_once(lambda dt: self.scan_files(), 0.1)
        # 定时更新进度 / 检测播放结束
        Clock.schedule_interval(self._update_progress, 0.5)
        return root

    # ---------- 权限 ----------
    def _request_permissions(self):
        try:
            from android.permissions import request_permissions, Permission
            perms = []
            if hasattr(Permission, 'READ_MEDIA_AUDIO'):
                perms.append(Permission.READ_MEDIA_AUDIO)
            if hasattr(Permission, 'READ_EXTERNAL_STORAGE'):
                perms.append(Permission.READ_EXTERNAL_STORAGE)
            if hasattr(Permission, 'WRITE_EXTERNAL_STORAGE'):
                perms.append(Permission.WRITE_EXTERNAL_STORAGE)

            def _granted(permissions, grants):
                # 权限授予后再扫描一次，确保能读到文件
                Clock.schedule_once(lambda dt: self.scan_files(), 0.3)

            request_permissions(perms, _granted)
        except Exception:
            pass

    # ---------- 扫描 ----------
    def _storage_root(self):
        if platform == 'android':
            return '/storage/emulated/0'
        return os.path.expanduser('~')

    def scan_files(self):
        root = self._storage_root()
        found = []
        for d in SCAN_DIRS:
            folder = os.path.join(root, d)
            if not os.path.isdir(folder):
                continue
            for name in sorted(os.listdir(folder)):
                if name.lower().endswith(AUDIO_EXTS):
                    found.append(os.path.join(folder, name))
        self.playlist = found
        if found:
            self.status_lbl.text = '共找到 %d 个录音文件' % len(found)
        else:
            self.status_lbl.text = '未找到录音，请确认文件在 Music/Recordings/Download 目录'
        self.list_layout.clear_widgets()
        for path in found:
            self.list_layout.add_widget(FileButton(path, self))
        if found:
            self.play_index(0)

    # ---------- 播放控制 ----------
    def _stop_current(self):
        if self.sound is not None:
            try:
                self.sound.stop()
            except Exception:
                pass
            self.sound = None

    def play_index(self, index):
        if not self.playlist:
            return
        self._stop_current()
        if self.shuffle and len(self.playlist) > 1:
            index = random.randrange(len(self.playlist))
        self.current_index = index % len(self.playlist)
        path = self.playlist[self.current_index]
        self.sound = SoundLoader.load(path)
        if self.sound:
            self.sound.volume = self.volume.value
            self.sound.play()
            self.now_lbl.text = os.path.basename(path)
            length = self.sound.length or 0
            self.progress.max = length if length > 0 else 1
            self.progress.value = 0
            self.time_tot.text = fmt_time(length)
            self.time_cur.text = '00:00'

    def play_file(self, path):
        if path in self.playlist:
            self.play_index(self.playlist.index(path))

    def toggle_play(self, instance=None):
        if self.sound is None:
            if self.playlist:
                self.play_index(self.current_index if self.current_index >= 0 else 0)
            return
        if self.sound.state == 'play':
            self.sound.stop()
        else:
            self.sound.play()

    def next(self, instance=None):
        if self.playlist:
            self.play_index(self.current_index + 1)

    def prev(self, instance=None):
        if self.playlist:
            self.play_index(self.current_index - 1)

    def toggle_shuffle(self, instance):
        self.shuffle = instance.state == 'down'
        instance.text = '随机 开' if self.shuffle else '随机 关'

    # ---------- 进度 / 音量 ----------
    def _on_seek_start(self, widget, touch):
        if widget.collide_point(*touch.pos):
            self._dragging = True

    def _on_seek_end(self, widget, touch):
        if self._dragging:
            self._dragging = False
            if self.sound and self.sound.length:
                self.sound.seek(self.progress.value)

    def _on_progress(self, widget, value):
        self.time_cur.text = fmt_time(value)

    def _on_volume(self, widget, value):
        if self.sound:
            self.sound.volume = value

    def _update_progress(self, dt):
        if self.sound is None or self._dragging:
            return
        try:
            pos = self.sound.get_pos()
        except Exception:
            pos = 0
        if pos and self.progress.max:
            self.progress.value = min(pos, self.progress.max)
            self.time_cur.text = fmt_time(pos)
            # 播放结束自动切下一首
            if self.sound.length and pos >= self.sound.length - 0.3:
                self.next()


if __name__ == '__main__':
    RecorderPlayerApp().run()
