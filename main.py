import os, json, math, wave, struct, random, hashlib
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.graphics import Color, Rectangle, Ellipse, Line
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.utils import get_color_from_hex
from kivy.core.window import Window

SECRET_SALT = "RetroPongSecret_99"
WIN_SCORE_LIMIT = 10

def make_hash(text):
    return hashlib.sha256((SECRET_SALT + text).encode()).hexdigest()

def generate_beep(filename, freq, duration_ms):
    if os.path.exists(filename):
        return
    sample_rate = 22050
    num_samples = int(sample_rate * (duration_ms / 1000.0))
    with wave.open(filename, 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        for i in range(num_samples):
            val = int(16000 * math.sin(2 * math.pi * freq * (i / sample_rate)))
            wav_file.writeframes(struct.pack('<h', val))

class PongGame(FloatLayout):
    def __init__(self, data_dir, **kwargs):
        super().__init__(**kwargs)
        self.data_dir = data_dir
        self.save_file = os.path.join(self.data_dir, "save.json")
        
        self.score_a = 0
        self.lives = 3
        self.coins = 0
        self.combo = 0
        self.xp = 0
        self.level = 1
        
        self.unlocked_skins = ["4"]
        self.current_skin = "4"
        self.unlocked_ball_colors = ["0"]
        self.current_ball_color_id = "0"
        self.used_codes = []
        self.infinite_codes = False
        
        self.is_paused = False
        self.game_over = False
        self.shop_open = False
        self.sound_enabled = True
        
        self.v_width = 800.0
        self.v_height = 600.0
        self.paddle_a_y = 300.0
        self.paddle_b_y = 300.0
        self.ball_x = 400.0
        self.ball_y = 300.0
        self.base_speed = 4.5
        self.ball_dx = self.base_speed
        self.ball_dy = self.base_speed
        self.obs_x = 400.0
        self.obs_y = 300.0
        
        self.anomaly_timer = 0.0
        self.anomaly_mode = "Норма"
        
        self.load_data()
        self.init_sounds()
        self.build_ui()
        
        Clock.schedule_interval(self.update, 1.0 / 60.0)

    def init_sounds(self):
        self.sounds = {}
        freqs = {"hit": 600, "combo": 850, "wall": 280, "score": 950, "lose": 180, "ui": 700}
        for name, f in freqs.items():
            path = os.path.join(self.data_dir, f"{name}.wav")
            generate_beep(path, f, 60 if name != "lose" else 200)
            self.sounds[name] = SoundLoader.load(path)

    def play_sound(self, name):
        if self.sound_enabled and name in self.sounds and self.sounds[name]:
            self.sounds[name].play()

    def load_data(self):
        if os.path.exists(self.save_file):
            try:
                with open(self.save_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.coins = data.get("coins", 0)
                    self.xp = data.get("xp", 0)
                    self.level = data.get("level", 1)
                    self.unlocked_skins = data.get("unlocked_skins", ["4"])
                    self.current_skin = data.get("current_skin", "4")
                    self.used_codes = data.get("used_codes", [])
                    self.infinite_codes = data.get("infinite_codes", False)
                    self.unlocked_ball_colors = data.get("unlocked_ball_colors", ["0"])
                    self.current_ball_color_id = data.get("current_ball_color_id", "0")
            except:
                pass

    def save_data(self):
        try:
            data = {
                "coins": self.coins,
                "xp": self.xp,
                "level": self.level,
                "unlocked_skins": self.unlocked_skins,
                "current_skin": self.current_skin,
                "used_codes": self.used_codes,
                "infinite_codes": self.infinite_codes,
                "unlocked_ball_colors": self.unlocked_ball_colors,
                "current_ball_color_id": self.current_ball_color_id
            }
            with open(self.save_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
        except:
            pass

    def build_ui(self):
        self.top_label = Label(
            text="", size_hint=(1, 0.12), pos_hint={"top": 1},
            font_size="16sp", bold=True, halign="center"
        )
        self.add_widget(self.top_label)

        self.center_label = Label(
            text="", size_hint=(0.8, 0.3), pos_hint={"center_x": 0.5, "center_y": 0.65},
            font_size="22sp", bold=True, halign="center"
        )
        self.add_widget(self.center_label)

        btn_bar = BoxLayout(size_hint=(1, 0.1), pos_hint={"y": 0}, spacing=5, padding=5)
        
        self.btn_shop = Button(text="МАГАЗИН", background_color=get_color_from_hex("#00ffcc"), color=(0,0,0,1), bold=True)
        self.btn_shop.bind(on_release=self.open_shop)
        
        self.btn_heart = Button(text="+Жизнь (30c)", background_color=get_color_from_hex("#ff0055"), bold=True)
        self.btn_heart.bind(on_release=self.buy_heart)
        
        self.btn_promo = Button(text="ПРОМОКОД", background_color=get_color_from_hex("#ffcc00"), color=(0,0,0,1), bold=True)
        self.btn_promo.bind(on_release=self.open_donation_panel)
        
        self.btn_pause = Button(text="ПАУЗА", background_color=get_color_from_hex("#334466"), bold=True)
        self.btn_pause.bind(on_release=self.toggle_pause)

        self.btn_sound = Button(text="ЗВУК: ВКЛ", background_color=get_color_from_hex("#334466"), bold=True)
        self.btn_sound.bind(on_release=self.toggle_sound)

        for b in [self.btn_shop, self.btn_heart, self.btn_promo, self.btn_pause, self.btn_sound]:
            btn_bar.add_widget(b)
        self.add_widget(btn_bar)

        self.btn_restart = Button(
            text="НАЧАТЬ ЗАНОВО", size_hint=(0.4, 0.12), pos_hint={"center_x": 0.5, "center_y": 0.35},
            background_color=get_color_from_hex("#00ffcc"), color=(0,0,0,1), bold=True, font_size="18sp"
        )
        self.btn_restart.bind(on_release=self.reset_game)
        self.btn_restart.opacity = 0
        self.btn_restart.disabled = True
        self.add_widget(self.btn_restart)

        self.update_ui_texts()

    def update_ui_texts(self):
        hearts = "♥" * self.lives if self.lives > 0 else "0"
        self.top_label.text = (
            f"LVL {self.level} [{self.xp}/{self.level*100} XP]  |  КОМБО: x{self.combo}  |  МОНЕТЫ: {self.coins}\n"
            f"ЖИЗНИ: {hearts}   |   ОЧКИ: {self.score_a} / {WIN_SCORE_LIMIT}   |   МОД: {self.anomaly_mode}"
        )
        self.btn_sound.text = "ЗВУК: ВКЛ" if self.sound_enabled else "ЗВУК: ВЫКЛ"

    def on_touch_move(self, touch):
        if self.is_paused or self.game_over or self.shop_open:
            return super().on_touch_move(touch)
        if touch.x < self.width * 0.5:
            scale_y = self.v_height / self.height
            target_y = touch.y * scale_y
            self.paddle_a_y = max(60, min(self.v_height - 60, target_y))
        return True

    def on_touch_down(self, touch):
        if not self.is_paused and not self.game_over and not self.shop_open:
            if touch.x < self.width * 0.5 and touch.y > self.height * 0.12:
                scale_y = self.v_height / self.height
                self.paddle_a_y = max(60, min(self.v_height - 60, touch.y * scale_y))
        return super().on_touch_down(touch)

    def toggle_sound(self, instance):
        self.sound_enabled = not self.sound_enabled
        self.play_sound("ui")
        self.update_ui_texts()

    def toggle_pause(self, instance):
        if self.game_over or self.shop_open:
            return
        self.is_paused = not self.is_paused
        self.play_sound("ui")
        self.center_label.text = "ПАУЗА" if self.is_paused else ""

    def buy_heart(self, instance):
        if self.coins >= 30 and self.lives < 5:
            self.coins -= 30
            self.lives += 1
            self.play_sound("score")
            self.save_data()
            self.update_ui_texts()
        else:
            self.play_sound("lose")

    def add_xp(self, amount):
        self.xp += amount
        while self.xp >= self.level * 100:
            self.xp -= self.level * 100
            self.level += 1
            self.play_sound("score")
        self.save_data()

    def reset_game(self, instance):
        self.score_a = 0
        self.combo = 0
        self.lives = 3
        self.game_over = False
        self.is_paused = False
        self.ball_x = 400.0
        self.ball_y = 300.0
        self.ball_dx = self.base_speed
        self.ball_dy = self.base_speed
        self.center_label.text = ""
        self.btn_restart.opacity = 0
        self.btn_restart.disabled = True
        self.play_sound("ui")
        self.update_ui_texts()

    def open_donation_panel(self, instance):
        if self.game_over:
            return
        self.is_paused = True
        layout = BoxLayout(orientation="vertical", padding=10, spacing=10)
        ti = TextInput(hint_text="Введите секретный промокод", multiline=False, font_size="18sp")
        btn_submit = Button(text="АКТИВИРОВАТЬ", size_hint=(1, 0.4), background_color=get_color_from_hex("#00ffcc"), color=(0,0,0,1))
        layout.add_widget(ti)
        layout.add_widget(btn_submit)

        popup = Popup(title="ДОНАТ-ПАНЕЛЬ", content=layout, size_hint=(0.7, 0.4))

        def check_code(btn):
            code = ti.text.upper().strip()
            popup.dismiss()
            if code:
                code_hash = make_hash(code)
                if code_hash == "644b748f06a9e663237d397524006c4106875705471c68c4c0162b4628d707f8":
                    self.infinite_codes = True
                    self.used_codes.clear()
                    self.center_label.text = "ВСЕ КОДЫ БЕСКОНЕЧНЫ!"
                    self.play_sound("score")
                elif not self.infinite_codes and code_hash in self.used_codes:
                    self.center_label.text = "Промокод уже использован!"
                    self.play_sound("lose")
                elif code_hash == "2463a4c32e6c016093b1a8a6842c8f7d90b3054759f3c336f97b4e4c7353988e":
                    self.coins += 500
                    if not self.infinite_codes: self.used_codes.append(code_hash)
                    self.center_label.text = "+500 МОНЕТ!"
                    self.play_sound("score")
                elif code_hash == "86657c9601151d688464444a2a04008d868c89b67780f685a2696c1f1a068e32":
                    self.coins += 1000000
                    if not self.infinite_codes: self.used_codes.append(code_hash)
                    self.center_label.text = "+1 000 000 МОНЕТ!"
                    self.play_sound("score")
                elif code_hash == "9b3556c20f9e536748636615f77e66948c6042a31c908d0791844c5452e0d413":
                    self.add_xp(1000)
                    if not self.infinite_codes: self.used_codes.append(code_hash)
                    self.center_label.text = "+1000 XP!"
                    self.play_sound("score")
                elif code_hash == "d35847e97a169918b371461231c922325f245421778c8c5c812246097a89668c":
                    for s in ["5", "6"]:
                        if s not in self.unlocked_skins: self.unlocked_skins.append(s)
                    for c in ["1", "2", "3"]:
                        if c not in self.unlocked_ball_colors: self.unlocked_ball_colors.append(c)
                    if not self.infinite_codes: self.used_codes.append(code_hash)
                    self.center_label.text = "ВСЕ СКИНЫ РАЗБЛОКИРОВАНЫ!"
                    self.play_sound("score")
                else:
                    self.center_label.text = "Неверный код!"
                    self.play_sound("lose")
            self.save_data()
            self.update_ui_texts()
            self.is_paused = False

        btn_submit.bind(on_release=check_code)
        popup.open()

    def open_shop(self, instance):
        if self.game_over:
            return
        self.shop_open = True
        self.is_paused = True
        
        layout = BoxLayout(orientation="vertical", padding=10, spacing=8)
        bal_lbl = Label(text=f"Ваш баланс: {self.coins} монет", size_hint=(1, 0.15), bold=True)
        layout.add_widget(bal_lbl)

        grid = GridLayout(cols=2, spacing=8)

        skins_info = [("4", "Ракетка: Бирюза", 0), ("5", "Ракетка: Золото", 50), ("6", "Ракетка: Розовый", 100)]
        for sid, name, price in skins_info:
            status = "В БОЮ" if self.current_skin == sid else ("Надеть" if sid in self.unlocked_skins else f"{price}c")
            btn = Button(text=f"{name}\n[{status}]")
            def on_skin(b, s=sid, p=price):
                if s in self.unlocked_skins:
                    self.current_skin = s
                    self.play_sound("ui")
                elif self.coins >= p:
                    self.coins -= p
                    self.unlocked_skins.append(s)
                    self.current_skin = s
                    self.play_sound("score")
                else:
                    self.play_sound("lose")
                self.save_data()
                self.update_ui_texts()
                popup.dismiss()
                self.open_shop(None)
            btn.bind(on_release=on_skin)
            grid.add_widget(btn)

        balls_info = [("0", "Мяч: Белый", 0), ("1", "Мяч: Красный", 40), ("2", "Мяч: Зеленый", 40), ("3", "Мяч: Голубой", 40)]
        for cid, name, price in balls_info:
            status = "В БОЮ" if self.current_ball_color_id == cid else ("Надеть" if cid in self.unlocked_ball_colors else f"{price}c")
            btn = Button(text=f"{name}\n[{status}]")
            def on_ball(b, c=cid, p=price):
                if c in self.unlocked_ball_colors:
                    self.current_ball_color_id = c
                    self.play_sound("ui")
                elif self.coins >= p:
                    self.coins -= p
                    self.unlocked_ball_colors.append(c)
                    self.current_ball_color_id = c
                    self.play_sound("score")
                else:
                    self.play_sound("lose")
                self.save_data()
                self.update_ui_texts()
                popup.dismiss()
                self.open_shop(None)
            btn.bind(on_release=on_ball)
            grid.add_widget(btn)

        layout.add_widget(grid)
        btn_close = Button(text="ЗАКРЫТЬ МАГАЗИН", size_hint=(1, 0.2), background_color=get_color_from_hex("#ff0055"))
        layout.add_widget(btn_close)

        popup = Popup(title="МЕГА-МАГАЗИН СКИНОВ", content=layout, size_hint=(0.85, 0.85), auto_dismiss=False)
        def close_shop(b):
            popup.dismiss()
            self.shop_open = False
            self.is_paused = False
            self.center_label.text = ""
        btn_close.bind(on_release=close_shop)
        popup.open()

    def update(self, dt):
        if not self.is_paused and not self.game_over and not self.shop_open:
            self.step_physics(dt)
        self.render_canvas()

    def step_physics(self, dt):
        self.anomaly_timer += dt
        if self.anomaly_timer > 10.0:
            self.anomaly_timer = 0.0
            self.anomaly_mode = random.choice(["Норма", "УСКОРЕНИЕ!", "ЗАМЕДЛЕНИЕ..."])
            self.obs_y = random.randint(150, 450)
            self.play_sound("wall")
            self.update_ui_texts()

        mod = 1.5 if self.anomaly_mode == "УСКОРЕНИЕ!" else (0.65 if self.anomaly_mode == "ЗАМЕДЛЕНИЕ..." else 1.0)

        if self.ball_dx > 0 and self.ball_x > 350:
            bot_speed = 7.5 if self.combo < 3 else 5.0
            if self.paddle_b_y < self.ball_y - 10 and self.paddle_b_y < self.v_height - 60:
                self.paddle_b_y += bot_speed
            elif self.paddle_b_y > self.ball_y + 10 and self.paddle_b_y > 60:
                self.paddle_b_y -= bot_speed

        self.ball_x += self.ball_dx * mod
        self.ball_y += self.ball_dy * mod

        if abs(self.ball_x - self.obs_x) < 25 and abs(self.ball_y - self.obs_y) < 25:
            overlap_x = 25 - abs(self.ball_x - self.obs_x)
            overlap_y = 25 - abs(self.ball_y - self.obs_y)
            if overlap_x < overlap_y:
                self.ball_dx *= -1
                self.ball_x = self.obs_x + (25 if self.ball_x > self.obs_x else -25)
            else:
                self.ball_dy *= -1
                self.ball_y = self.obs_y + (25 if self.ball_y > self.obs_y else -25)
            self.ball_dy += random.choice([-0.5, 0.5])
            self.play_sound("wall")

        if self.ball_y > self.v_height - 20:
            self.ball_y = self.v_height - 20
            self.ball_dy *= -1
            self.play_sound("wall")
        elif self.ball_y < 20:
            self.ball_y = 20
            self.ball_dy *= -1
            self.play_sound("wall")

        if self.ball_x > self.v_width - 10:
            self.score_a += 1
            self.play_sound("score")
            self.ball_x = 400.0
            self.ball_y = 300.0
            self.ball_dx = -self.base_speed
            self.add_xp(30)
            self.update_ui_texts()

        if self.ball_x < 10:
            self.combo = 0
            self.lives -= 1
            self.play_sound("lose")
            self.ball_x = 400.0
            self.ball_y = 300.0
            self.ball_dx = self.base_speed
            self.update_ui_texts()

        if self.score_a >= WIN_SCORE_LIMIT or self.lives <= 0:
            self.game_over = True
            self.btn_restart.opacity = 1
            self.btn_restart.disabled = False
            if self.score_a >= WIN_SCORE_LIMIT:
                self.coins += 50
                self.add_xp(150)
                self.save_data()
                self.center_label.text = "ВЫ ПОБЕДИЛИ!\n+50 МОНЕТ"
                self.play_sound("score")
            else:
                self.center_label.text = "ИГРА ОКОНЧЕНА"
                self.play_sound("lose")
            self.update_ui_texts()

        if self.ball_dx < 0 and (35 <= self.ball_x <= 60):
            if abs(self.ball_y - self.paddle_a_y) < 55:
                self.ball_x = 60
                self.combo += 1
                self.ball_dx = 7.5 if self.combo >= 3 else 6.0
                self.play_sound("combo" if self.combo >= 3 else "hit")
                self.add_xp(15)
                self.update_ui_texts()

        if self.ball_dx > 0 and (740 <= self.ball_x <= 765):
            if abs(self.ball_y - self.paddle_b_y) < 55:
                self.ball_x = 740
                self.ball_dx = -self.base_speed
                self.play_sound("hit")
                self.update_ui_texts()

    def render_canvas(self):
        self.canvas.before.clear()
        sx = self.width / self.v_width
        sy = (self.height * 0.78) / self.v_height
        offset_y = self.height * 0.1

        with self.canvas.before:
            Color(*get_color_from_hex("#0d0e15"))
            Rectangle(pos=self.pos, size=self.size)

            Color(*get_color_from_hex("#334466"))
            Line(points=[0, offset_y, self.width, offset_y], width=2)
            Line(points=[0, offset_y + self.v_height * sy, self.width, offset_y + self.v_height * sy], width=2)

            zone_hex = "#00ff66" if (self.ball_dx < 0 and self.ball_x < 400) else "#005522"
            Color(*get_color_from_hex(zone_hex))
            Line(points=[35 * sx, offset_y, 35 * sx, offset_y + self.v_height * sy], width=1.2)
            Line(points=[60 * sx, offset_y, 60 * sx, offset_y + self.v_height * sy], width=1.2)

            skin_colors = {"4": "#00ffcc", "5": "#ffd700", "6": "#ff00ff"}
            Color(*get_color_from_hex(skin_colors.get(self.current_skin, "#00ffcc")))
            Rectangle(pos=(40 * sx, offset_y + (self.paddle_a_y - 50) * sy), size=(18 * sx, 100 * sy))

            Color(*get_color_from_hex("#ff0055"))
            Rectangle(pos=(742 * sx, offset_y + (self.paddle_b_y - 50) * sy), size=(18 * sx, 100 * sy))

            Color(*get_color_from_hex("#ffcc00"))
            Rectangle(pos=((self.obs_x - 18) * sx, offset_y + (self.obs_y - 18) * sy), size=(36 * sx, 36 * sy))

            ball_colors = {"0": "#ffffff", "1": "#ff3366", "2": "#33ff66", "3": "#00ffff"}
            b_hex = "#ffd700" if self.combo >= 3 else ball_colors.get(self.current_ball_color_id, "#ffffff")
            Color(*get_color_from_hex(b_hex))
            Ellipse(pos=((self.ball_x - 10) * sx, offset_y + (self.ball_y - 10) * sy), size=(20 * sx, 20 * sy))

class RetroPongApp(App):
    def build(self):
        Window.clearcolor = get_color_from_hex("#0d0e15")
        return PongGame(data_dir=self.user_data_dir)

if __name__ == "__main__":
    RetroPongApp().run()
