"""
╔══════════════════════════════════════════════════════════════════╗
║         BIG BET WINNING — APP KAMILI (TOLEO LA 2.0)            ║
║  ✅ Football Data API  ✅ Pesapal Payments  ✅ Android Intents  ║
╚══════════════════════════════════════════════════════════════════╝

MAHITAJI (pip install):
    pip install kivy requests

FUNGUA:
    python big_bet_winning.py
"""

import threading
import webbrowser
import requests
import json
from datetime import datetime, timedelta

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, RoundedRectangle

# ─── FUNGUA URL KWA ANDROID AU DESKTOP ───────────────────────────────────────
def open_url(url):
    """Fungua URL — inafanya kazi Android NA Desktop"""
    try:
        # Jaribu Android kwanza
        from android import mActivity  # type: ignore  (inapatikana APK tu)
        from jnius import autoclass    # type: ignore
        Intent   = autoclass("android.content.Intent")
        Uri      = autoclass("android.net.Uri")
        intent   = Intent(Intent.ACTION_VIEW)
        intent.setData(Uri.parse(url))
        mActivity.startActivity(intent)
    except ImportError:
        # Desktop fallback
        webbrowser.open(url)


# ══════════════════════════════════════════════════════════════════
#  ⚙️  MIPANGILIO YA API NA MALIPO
# ══════════════════════════════════════════════════════════════════
FOOTBALL_API_KEY    = "48f8f9e2b10a4db48f8c47b538ef8da0"
PESAPAL_CONSUMER_KEY    = "4j8F9g2k1M0n3P5q7R9s1T3v5W7x9Y1"
PESAPAL_CONSUMER_SECRET = "mN2bV4cX6zL8kJ0hG5fD3sA1qW3eR5tY"

# Pesapal Sandbox = True kwa majaribio, False kwa uzalishaji halisi
PESAPAL_SANDBOX = True

PESAPAL_BASE = (
    "https://cybqa.pesapal.com/pesapalv3"
    if PESAPAL_SANDBOX else
    "https://pay.pesapal.com/v3"
)

AFFILIATE_LINKS = {
    "1xbet":     "https://reffpa.com/L?tag=d_5709010m_1599c_&site=5709010&ad=184322",
    "betwinner": "https://bwredir.com/2YX3",
    "melbet":    "https://refpa3665.com/L?tag=d_5711681m_1599c_&site=5711681&ad=184322",
}

PROMO_CODES = {
    "1xbet":     "1x_184322",
    "betwinner": "BIGBETWINNING",
    "melbet":    "ml_2791712",
}

VIP_PRICE_TZS = 2000   # Shilingi za Tanzania


# ══════════════════════════════════════════════════════════════════
#  🌐 FOOTBALL DATA API — Mechi za Kweli
# ══════════════════════════════════════════════════════════════════
class FootballAPI:
    BASE = "https://api.football-data.org/v4"
    HEADERS = {"X-Auth-Token": FOOTBALL_API_KEY}

    # Ligi maarufu (IDs za football-data.org)
    LEAGUES = {
        "Premier League": 39,
        "La Liga":        140,
        "Serie A":        135,
        "Bundesliga":     78,
        "Ligue 1":        61,
    }

    @classmethod
    def get_todays_matches(cls):
        """Rudisha mechi za leo na kesho kutoka API"""
        today    = datetime.utcnow().strftime("%Y-%m-%d")
        tomorrow = (datetime.utcnow() + timedelta(days=1)).strftime("%Y-%m-%d")
        url = f"{cls.BASE}/matches?dateFrom={today}&dateTo={tomorrow}"
        try:
            r = requests.get(url, headers=cls.HEADERS, timeout=10)
            r.raise_for_status()
            data = r.json()
            matches = []
            for m in data.get("matches", []):
                home  = m["homeTeam"]["name"]
                away  = m["awayTeam"]["name"]
                utc   = m.get("utcDate", "")
                # Badilisha UTC → EAT (UTC+3)
                try:
                    dt_utc = datetime.strptime(utc, "%Y-%m-%dT%H:%M:%SZ")
                    dt_eat = dt_utc + timedelta(hours=3)
                    time_str = dt_eat.strftime("%H:%M EAT")
                except Exception:
                    time_str = "TBA"
                comp  = m.get("competition", {}).get("name", "")
                status = m.get("status", "")
                score_h = m.get("score", {}).get("fullTime", {}).get("home")
                score_a = m.get("score", {}).get("fullTime", {}).get("away")
                score_str = ""
                if status == "FINISHED" and score_h is not None:
                    score_str = f"{score_h} - {score_a}"
                elif status == "IN_PLAY":
                    score_str = "⚽ LIVE"
                matches.append({
                    "home": home, "away": away,
                    "time": time_str, "competition": comp,
                    "status": status, "score": score_str,
                })
            return matches
        except requests.exceptions.ConnectionError:
            return [{"error": "Hakuna mtandao. Angalia WiFi yako."}]
        except requests.exceptions.HTTPError as e:
            if "403" in str(e) or "401" in str(e):
                return [{"error": "API Key batili au imekwisha. Angalia FOOTBALL_API_KEY."}]
            return [{"error": f"Hitilafu ya API: {e}"}]
        except Exception as e:
            return [{"error": f"Hitilafu isiyojulikana: {e}"}]


# ══════════════════════════════════════════════════════════════════
#  💳 PESAPAL API — Malipo Halisi
# ══════════════════════════════════════════════════════════════════
class PesapalAPI:
    _token = None
    _token_expiry = None

    @classmethod
    def get_token(cls):
        """Pata Bearer Token ya Pesapal"""
        if cls._token and cls._token_expiry and datetime.utcnow() < cls._token_expiry:
            return cls._token
        url = f"{PESAPAL_BASE}/api/Auth/RequestToken"
        payload = {
            "consumer_key":    PESAPAL_CONSUMER_KEY,
            "consumer_secret": PESAPAL_CONSUMER_SECRET,
        }
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=10)
            r.raise_for_status()
            data = r.json()
            cls._token = data.get("token")
            # Token inaisha baada ya dakika 50
            cls._token_expiry = datetime.utcnow() + timedelta(minutes=50)
            return cls._token
        except Exception as e:
            return None

    @classmethod
    def register_ipn(cls, token, callback_url):
        """Sajili IPN (Instant Payment Notification) URL"""
        url = f"{PESAPAL_BASE}/api/URLSetup/RegisterIPN"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type":  "application/json",
            "Accept":        "application/json",
        }
        payload = {"url": callback_url, "ipn_notification_type": "GET"}
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=10)
            r.raise_for_status()
            return r.json().get("ipn_id")
        except Exception:
            return None

    @classmethod
    def submit_order(cls, token, ipn_id, phone, amount, order_id, description):
        """Wasilisha Ombi la Malipo kwa Pesapal"""
        url = f"{PESAPAL_BASE}/api/Transactions/SubmitOrderRequest"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type":  "application/json",
            "Accept":        "application/json",
        }
        payload = {
            "id":          order_id,
            "currency":    "TZS",
            "amount":      amount,
            "description": description,
            "callback_url": "https://bigbetwinning.com/payment/callback",
            "notification_id": ipn_id,
            "billing_address": {
                "phone_number": phone,
                "country_code": "TZ",
            },
        }
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=10)
            r.raise_for_status()
            data = r.json()
            return {
                "redirect_url": data.get("redirect_url"),
                "order_tracking_id": data.get("order_tracking_id"),
            }
        except Exception as e:
            return {"error": str(e)}

    @classmethod
    def check_payment_status(cls, token, order_tracking_id):
        """Angalia hali ya malipo"""
        url = f"{PESAPAL_BASE}/api/Transactions/GetTransactionStatus?orderTrackingId={order_tracking_id}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept":        "application/json",
        }
        try:
            r = requests.get(url, headers=headers, timeout=10)
            r.raise_for_status()
            data = r.json()
            return data.get("payment_status_description", "PENDING")
        except Exception:
            return "UNKNOWN"


# ══════════════════════════════════════════════════════════════════
#  🎨 WIDGETS ZA UI
# ══════════════════════════════════════════════════════════════════
class BgBox(BoxLayout):
    def __init__(self, bg, **kw):
        super().__init__(**kw)
        self._bg = bg
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self._bg)
            Rectangle(pos=self.pos, size=self.size)


class Card(BoxLayout):
    def __init__(self, color, radius=12, **kw):
        super().__init__(**kw)
        self._color = color
        self._radius = radius
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self._color)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radius])


def gold_btn(text, callback, font_size="12sp", height=38):
    btn = Button(
        text=text, font_size=font_size, bold=True,
        background_color=[0.96, 0.62, 0.04, 1],
        background_normal='', color=[0, 0, 0, 1],
        size_hint_y=None, height=height,
    )
    btn.bind(on_release=callback)
    return btn


def section_label(text):
    lbl = Label(
        text=text, bold=True, font_size="14sp",
        color=[0.96, 0.62, 0.04, 1],
        size_hint_y=None, height=30,
        halign="left",
    )
    lbl.bind(size=lbl.setter("text_size"))
    return lbl


# ══════════════════════════════════════════════════════════════════
#  📱 APP KUU
# ══════════════════════════════════════════════════════════════════
class BigBetWinningApp(App):
    def build(self):
        self.vip_unlocked = False
        self.pesapal_token = None
        self.pending_order_id = None

        root = BgBox([0.05, 0.06, 0.08, 1], orientation="vertical")

        # ── TOP BAR ──────────────────────────────────────────────
        top = BgBox([0.09, 0.10, 0.14, 1], orientation="horizontal",
                    size_hint_y=None, height=60, padding=[15, 0])
        lbl_title = Label(
            text="🔥 Big Bet Winning", bold=True, font_size="20sp",
            color=[0.96, 0.62, 0.04, 1], halign="left",
        )
        lbl_title.bind(size=lbl_title.setter("text_size"))
        lbl_owner = Label(
            text="Owner: Daudi Sengo", font_size="11sp",
            color=[0.5, 0.5, 0.5, 1], halign="right",
        )
        lbl_owner.bind(size=lbl_owner.setter("text_size"))
        top.add_widget(lbl_title)
        top.add_widget(lbl_owner)
        root.add_widget(top)

        # ── SCROLL ───────────────────────────────────────────────
        scroll = ScrollView(do_scroll_x=False)
        self.container = BoxLayout(
            orientation="vertical", padding=12, spacing=12,
            size_hint_y=None,
        )
        self.container.bind(minimum_height=self.container.setter("height"))
        scroll.add_widget(self.container)
        root.add_widget(scroll)

        # ── YALIYOMO ─────────────────────────────────────────────
        self._build_affiliate_banners()
        self._build_matches_section()
        self._build_vip_section()

        # ── STICKY FOOTER (MELBET) ────────────────────────────────
        footer = BgBox([0.09, 0.10, 0.14, 1], orientation="horizontal",
                       size_hint_y=None, height=55, padding=[12, 8])
        footer_lbl = Label(
            text=f"📊 MELBET | CODE: {PROMO_CODES['melbet']}",
            bold=True, font_size="12sp", color=[1, 1, 1, 1],
        )
        footer_lbl.bind(size=footer_lbl.setter("text_size"))
        footer_btn = gold_btn(
            "Sajili Melbet", lambda x: open_url(AFFILIATE_LINKS["melbet"]),
            height=38,
        )
        footer_btn.size_hint_x = None
        footer_btn.width = 130
        footer.add_widget(footer_lbl)
        footer.add_widget(footer_btn)
        root.add_widget(footer)

        # Pakia mechi za kweli background
        threading.Thread(target=self._load_matches, daemon=True).start()

        return root

    # ─────────────────────────────────────────────────────────────
    #  BANNERS ZA AFFILIATE
    # ─────────────────────────────────────────────────────────────
    def _build_affiliate_banners(self):
        c = self.container

        # 1xBet Banner
        b1 = Card([0.11, 0.31, 0.84, 1], orientation="vertical",
                  padding=12, spacing=6, size_hint_y=None, height=125)
        b1.add_widget(Label(
            text="1XBET — Bonus ya 200%", bold=True,
            font_size="15sp", color=[1, 1, 1, 1],
        ))
        b1.add_widget(Label(
            text=f"Msimbo wa Promo: {PROMO_CODES['1xbet']}",
            font_size="12sp", color=[0.96, 0.62, 0.04, 1],
        ))
        b1.add_widget(gold_btn(
            f"Sajili 1xBet | CODE: {PROMO_CODES['1xbet']}",
            lambda x: open_url(AFFILIATE_LINKS["1xbet"]),
        ))
        c.add_widget(b1)

        # BetWinner Banner
        b2 = Card([0.02, 0.47, 0.24, 1], orientation="vertical",
                  padding=12, spacing=6, size_hint_y=None, height=125)
        b2.add_widget(Label(
            text="BETWINNER — Bonus Maalum", bold=True,
            font_size="15sp", color=[1, 1, 1, 1],
        ))
        b2.add_widget(Label(
            text=f"Msimbo wa Promo: {PROMO_CODES['betwinner']}",
            font_size="12sp", color=[0.96, 0.62, 0.04, 1],
        ))
        btn2 = Button(
            text=f"Cheza BetWinner | CODE: {PROMO_CODES['betwinner']}",
            font_size="11sp", bold=True,
            background_color=[1, 1, 1, 1], background_normal='',
            color=[0.02, 0.47, 0.24, 1],
            size_hint_y=None, height=38,
        )
        btn2.bind(on_release=lambda x: open_url(AFFILIATE_LINKS["betwinner"]))
        b2.add_widget(btn2)
        c.add_widget(b2)

    # ─────────────────────────────────────────────────────────────
    #  SEHEMU YA MECHI (Football API)
    # ─────────────────────────────────────────────────────────────
    def _build_matches_section(self):
        self.container.add_widget(section_label("⚽ MECHI ZA LEO — LIVE DATA"))
        self.matches_box = BoxLayout(
            orientation="vertical", spacing=8,
            size_hint_y=None,
        )
        self.matches_box.bind(minimum_height=self.matches_box.setter("height"))

        # Kionyeshi cha kupakia
        self.loading_label = Label(
            text="⏳ Inapakia mechi kutoka API...",
            font_size="12sp", color=[0.6, 0.6, 0.6, 1],
            size_hint_y=None, height=40,
        )
        self.matches_box.add_widget(self.loading_label)
        self.container.add_widget(self.matches_box)

    def _load_matches(self):
        """Pakia mechi background thread"""
        matches = FootballAPI.get_todays_matches()
        Clock.schedule_once(lambda dt: self._show_matches(matches), 0)

    def _show_matches(self, matches):
        """Onyesha mechi kwenye UI (main thread)"""
        self.matches_box.clear_widgets()

        if not matches:
            self.matches_box.add_widget(Label(
                text="Hakuna mechi leo.",
                font_size="12sp", color=[0.6, 0.6, 0.6, 1],
                size_hint_y=None, height=40,
            ))
            return

        # Kama kuna hitilafu
        if "error" in matches[0]:
            err_lbl = Label(
                text=f"⚠️ {matches[0]['error']}",
                font_size="11sp", color=[1, 0.4, 0.4, 1],
                size_hint_y=None, height=50,
                halign="center",
            )
            err_lbl.bind(size=err_lbl.setter("text_size"))
            self.matches_box.add_widget(err_lbl)
            return

        for m in matches[:12]:  # Onyesha mechi 12 tu
            card = Card([0.09, 0.10, 0.14, 1], orientation="horizontal",
                        padding=10, size_hint_y=None, height=80)

            # Timu + muda
            teams_box = BoxLayout(orientation="vertical", spacing=3)
            home_lbl = Label(
                text=f"⚽ {m['home']}", font_size="13sp",
                bold=True, color=[0.9, 0.9, 0.9, 1], halign="left",
            )
            home_lbl.bind(size=home_lbl.setter("text_size"))
            away_lbl = Label(
                text=f"⚽ {m['away']}", font_size="13sp",
                bold=True, color=[0.9, 0.9, 0.9, 1], halign="left",
            )
            away_lbl.bind(size=away_lbl.setter("text_size"))
            meta_lbl = Label(
                text=f"{m['time']} | {m['competition']}",
                font_size="10sp", color=[0.5, 0.5, 0.5, 1], halign="left",
            )
            meta_lbl.bind(size=meta_lbl.setter("text_size"))
            teams_box.add_widget(home_lbl)
            teams_box.add_widget(away_lbl)
            teams_box.add_widget(meta_lbl)

            # Matokeo / hali
            status_box = BoxLayout(
                orientation="vertical", size_hint_x=None, width=90,
            )
            score_text = m["score"] if m["score"] else m["status"]
            score_color = (
                [0.2, 0.8, 0.6, 1] if m["status"] == "IN_PLAY"
                else [0.96, 0.62, 0.04, 1]
            )
            sc_lbl = Label(
                text=score_text, font_size="12sp",
                bold=True, color=score_color, halign="center",
            )
            sc_lbl.bind(size=sc_lbl.setter("text_size"))
            status_box.add_widget(sc_lbl)

            card.add_widget(teams_box)
            card.add_widget(status_box)
            self.matches_box.add_widget(card)

        # Kitufe cha kuonyesha upya
        refresh_btn = gold_btn(
            "🔄 Onyesha Upya Mechi",
            lambda x: self._refresh_matches(),
            height=36,
        )
        self.matches_box.add_widget(refresh_btn)

    def _refresh_matches(self):
        self.matches_box.clear_widgets()
        self.matches_box.add_widget(Label(
            text="⏳ Inapakia...", font_size="12sp",
            color=[0.6, 0.6, 0.6, 1], size_hint_y=None, height=40,
        ))
        threading.Thread(target=self._load_matches, daemon=True).start()

    # ─────────────────────────────────────────────────────────────
    #  VIP SECTION + PESAPAL
    # ─────────────────────────────────────────────────────────────
    def _build_vip_section(self):
        self.container.add_widget(section_label("💎 VIP PREMIUM CHANNELS"))

        self.vip_card = Card(
            [0.09, 0.10, 0.14, 1], orientation="vertical",
            padding=15, spacing=8, size_hint_y=None, height=140,
        )
        self._refresh_vip_card()
        self.container.add_widget(self.vip_card)

    def _refresh_vip_card(self):
        self.vip_card.clear_widgets()
        if self.vip_unlocked:
            # VIP imefunguliwa
            self.vip_card.add_widget(Label(
                text="✅ VIP IMEFUNGULIWA!",
                bold=True, font_size="16sp", color=[0.2, 0.8, 0.6, 1],
            ))
            self.vip_card.add_widget(Label(
                text="Odds za siri 5+ zinakuja kila siku.\nAngalia updates zako.",
                font_size="12sp", color=[0.8, 0.8, 0.8, 1],
                halign="center",
            ))
        else:
            # VIP imefungwa
            self.vip_card.add_widget(Label(
                text="🔒 MECHI ZA UHAKIKA — VIP",
                bold=True, font_size="15sp", color=[1, 1, 1, 1],
                halign="center",
            ))
            self.vip_card.add_widget(Label(
                text=f"Lipia TZS {VIP_PRICE_TZS:,}/= kupata odds za siri kila siku.",
                font_size="11sp", color=[0.6, 0.6, 0.6, 1],
                halign="center",
            ))
            self.vip_card.add_widget(gold_btn(
                f"💳 LIPIA VIP (TZS {VIP_PRICE_TZS:,})",
                self._show_payment_form,
                font_size="13sp", height=42,
            ))

    def _show_payment_form(self, *_):
        """Fomu ya kuingiza nambari ya simu"""
        content = BoxLayout(orientation="vertical", padding=15, spacing=12)
        content.add_widget(Label(
            text="Ingiza Nambari ya Simu (M-Pesa / Tigo Pesa)",
            font_size="13sp", bold=True, color=[0.96, 0.62, 0.04, 1],
            size_hint_y=None, height=35,
        ))
        phone_input = TextInput(
            hint_text="Mfano: 0712345678",
            font_size="15sp", multiline=False,
            size_hint_y=None, height=44,
            input_filter="int",
        )
        content.add_widget(phone_input)

        status_lbl = Label(
            text="", font_size="11sp",
            color=[0.5, 0.8, 0.5, 1],
            size_hint_y=None, height=30,
        )
        content.add_widget(status_lbl)

        popup = Popup(
            title="💳 Malipo ya VIP — Pesapal",
            content=content, size_hint=(0.9, 0.55),
            background_color=[0.09, 0.10, 0.14, 1],
            title_color=[0.96, 0.62, 0.04, 1],
        )

        def do_payment(_):
            phone = phone_input.text.strip()
            if len(phone) < 9:
                status_lbl.text = "⚠️ Ingiza nambari sahihi!"
                status_lbl.color = [1, 0.4, 0.4, 1]
                return
            status_lbl.text = "⏳ Inaunganisha Pesapal..."
            status_lbl.color = [0.6, 0.6, 0.6, 1]
            threading.Thread(
                target=self._process_payment,
                args=(phone, status_lbl, popup),
                daemon=True,
            ).start()

        content.add_widget(gold_btn(
            "💳 Lipia Sasa",
            do_payment, height=44,
        ))
        content.add_widget(Button(
            text="Funga", size_hint_y=None, height=36,
            background_color=[0.3, 0.3, 0.3, 1],
            background_normal='', color=[1, 1, 1, 1],
            on_release=popup.dismiss,
        ))
        popup.open()

    def _process_payment(self, phone, status_lbl, popup):
        """Endesha mfumo wa malipo Pesapal (background thread)"""
        def update(msg, color=(0.6, 0.6, 0.6, 1)):
            Clock.schedule_once(lambda dt: setattr(status_lbl, "text", msg), 0)
            Clock.schedule_once(lambda dt: setattr(status_lbl, "color", list(color)), 0)

        # Hatua 1: Pata Token
        update("⏳ Inaunganisha Pesapal...")
        token = PesapalAPI.get_token()
        if not token:
            update("❌ Imeshindwa kuunganisha Pesapal. Jaribu tena.", (1, 0.4, 0.4, 1))
            return

        # Hatua 2: Sajili IPN
        update("⏳ Inasajili IPN...")
        ipn_id = PesapalAPI.register_ipn(token, "https://bigbetwinning.com/payment/ipn")
        if not ipn_id:
            update("⚠️ IPN haikusajiliwa, inaendelea...", (1, 0.8, 0.2, 1))
            ipn_id = "default-ipn"

        # Hatua 3: Wasilisha Ombi
        import uuid
        order_id = str(uuid.uuid4())[:8].upper()
        update(f"⏳ Inatuma ombi la TZS {VIP_PRICE_TZS:,}...")
        result = PesapalAPI.submit_order(
            token, ipn_id, phone,
            VIP_PRICE_TZS, order_id,
            "Big Bet Winning VIP Subscription",
        )

        if "error" in result:
            update(f"❌ Hitilafu: {result['error']}", (1, 0.4, 0.4, 1))
            return

        redirect_url = result.get("redirect_url")
        self.pending_order_id = result.get("order_tracking_id")

        # Hatua 4: Fungua ukurasa wa malipo
        if redirect_url:
            update("✅ Inakuelekeza kwa malipo...", (0.2, 0.8, 0.6, 1))
            Clock.schedule_once(lambda dt: [popup.dismiss(), open_url(redirect_url)], 1)
            # Angalia hali baada ya sekunde 15
            Clock.schedule_once(
                lambda dt: self._check_payment_status(token),
                15,
            )
        else:
            update("⚠️ Hakuna redirect URL. Wasiliana na msaada.", (1, 0.8, 0.2, 1))

    def _check_payment_status(self, token, *_):
        """Angalia malipo baada ya muda"""
        if not self.pending_order_id:
            return
        def _check():
            status = PesapalAPI.check_payment_status(token, self.pending_order_id)
            if status == "Completed":
                Clock.schedule_once(lambda dt: self._unlock_vip(), 0)
            else:
                # Jaribu tena baada ya sekunde 10
                Clock.schedule_once(
                    lambda dt: self._check_payment_status(token),
                    10,
                )
        threading.Thread(target=_check, daemon=True).start()

    def _unlock_vip(self):
        """Fungua VIP baada ya malipo kukamilika"""
        self.vip_unlocked = True
        self._refresh_vip_card()
        # Arifa
        popup = Popup(
            title="🎉 VIP Imefunguliwa!",
            content=Label(
                text="Hongera! Umefanikiwa kujiunga VIP.\nUtapata odds za siri kila siku!",
                font_size="13sp", color=[0.2, 0.8, 0.6, 1],
                halign="center",
            ),
            size_hint=(0.85, 0.4),
            background_color=[0.09, 0.10, 0.14, 1],
            title_color=[0.96, 0.62, 0.04, 1],
        )
        popup.open()
        Clock.schedule_once(lambda dt: popup.dismiss(), 4)


if __name__ == "__main__":
    BigBetWinningApp().run()
