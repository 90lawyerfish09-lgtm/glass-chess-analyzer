import os
import threading
import shutil
from pathlib import Path

import chess
import chess.pgn
import chess.engine

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Rectangle


BG = (0.035, 0.047, 0.075, 1)
PANEL = (0.10, 0.13, 0.19, 0.88)
ACCENT = (0.40, 0.88, 0.82, 1)
LIGHT_SQ = (0.68, 0.77, 0.78, 1)
DARK_SQ = (0.18, 0.25, 0.32, 1)
HIGHLIGHT = (0.95, 0.77, 0.34, 1)

PIECES = {
    (chess.WHITE, chess.KING): "♔", (chess.WHITE, chess.QUEEN): "♕",
    (chess.WHITE, chess.ROOK): "♖", (chess.WHITE, chess.BISHOP): "♗",
    (chess.WHITE, chess.KNIGHT): "♘", (chess.WHITE, chess.PAWN): "♙",
    (chess.BLACK, chess.KING): "♚", (chess.BLACK, chess.QUEEN): "♛",
    (chess.BLACK, chess.ROOK): "♜", (chess.BLACK, chess.BISHOP): "♝",
    (chess.BLACK, chess.KNIGHT): "♞", (chess.BLACK, chess.PAWN): "♟",
}


class GlassPanel(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*PANEL)
            self.bg_rect = RoundedRectangle(radius=[dp(18)])
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size


class ChessApp(App):
    def build(self):
        self.title = "Glass Chess Analyzer"
        Window.clearcolor = BG
        self.board = chess.Board()
        self.positions = [self.board.copy()]
        self.sans = []
        self.selected = None
        self.engine = None
        self.engine_path = None
        self.analysis_text = "Engine ready when Stockfish is installed."
        self.best_move = None

        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        header = BoxLayout(size_hint_y=None, height=dp(48))
        title = Label(text="[b]GLASS[/b]  CHESS LAB", markup=True, font_size="20sp",
                      color=(0.91, 0.96, 1, 1), halign="left")
        title.bind(size=lambda w, s: setattr(w, "text_size", s))
        header.add_widget(title)
        header.add_widget(self.make_button("IMPORT PGN", self.import_pgn, width=dp(112)))
        root.add_widget(header)

        main = BoxLayout(spacing=dp(10))
        board_panel = GlassPanel(orientation="vertical", padding=dp(10), spacing=dp(8))
        self.eval_label = Label(text="EVALUATION  •  —", size_hint_y=None, height=dp(28),
                                color=ACCENT, font_size="12sp")
        board_panel.add_widget(self.eval_label)

        board_area = BoxLayout(spacing=dp(5))
        self.eval_bar = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(12))
        with self.eval_bar.canvas:
            Color(0.1, 0.12, 0.16, 1)
            self.eval_bg = Rectangle(pos=self.eval_bar.pos, size=self.eval_bar.size)
            Color(0.88, 0.91, 0.92, 1)
            self.eval_white = Rectangle(pos=self.eval_bar.pos, size=(self.eval_bar.width, 0))
        self.eval_bar.bind(pos=self.update_eval_bar, size=self.update_eval_bar)
        board_area.add_widget(self.eval_bar)

        self.squares = GridLayout(cols=8, spacing=dp(1))
        self.square_buttons = []
        for rank in range(7, -1, -1):
            for file_ in range(8):
                sq = chess.square(file_, rank)
                btn = Button(text="", font_size="27sp", background_normal="",
                             background_down="", color=(0.97, 0.98, 1, 1))
                btn.bind(on_release=lambda instance, s=sq: self.tap_square(s))
                self.square_buttons.append((sq, btn))
                self.squares.add_widget(btn)
        board_area.add_widget(self.squares)
        board_panel.add_widget(board_area)

        nav = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        nav.add_widget(self.make_button("⟲ RESET", self.reset_board))
        nav.add_widget(self.make_button("‹ PREV", self.prev_move))
        nav.add_widget(self.make_button("NEXT ›", self.next_move))
        board_panel.add_widget(nav)
        main.add_widget(board_panel)

        side = BoxLayout(orientation="vertical", size_hint_x=0.72, spacing=dp(8))
        analysis_panel = GlassPanel(orientation="vertical", padding=dp(10), spacing=dp(7))
        analysis_panel.add_widget(Label(text="ENGINE ANALYSIS", size_hint_y=None, height=dp(24),
                                        color=ACCENT, font_size="12sp"))
        self.analysis_label = Label(text=self.analysis_text, halign="left", valign="top",
                                   color=(0.88, 0.92, 0.97, 1), font_size="13sp")
        self.analysis_label.bind(size=lambda w, s: setattr(w, "text_size", s))
        analysis_panel.add_widget(self.analysis_label)
        analysis_panel.add_widget(self.make_button("ANALYZE POSITION", self.analyze))
        analysis_panel.add_widget(self.make_button("BRILLIANT CHECK", self.brilliant_check))
        side.add_widget(analysis_panel)

        history_panel = GlassPanel(orientation="vertical", padding=dp(9), spacing=dp(5))
        history_panel.add_widget(Label(text="MOVE HISTORY", size_hint_y=None, height=dp(24),
                                       color=ACCENT, font_size="12sp"))
        scroll = ScrollView()
        self.history_label = Label(text="No moves yet", size_hint_y=None, halign="left",
                                   valign="top", color=(0.85, 0.89, 0.94, 1), font_size="13sp")
        self.history_label.bind(texture_size=lambda w, s: setattr(w, "height", s[1]))
        self.history_label.bind(width=lambda w, s: setattr(w, "text_size", (s, None)))
        scroll.add_widget(self.history_label)
        history_panel.add_widget(scroll)
        side.add_widget(history_panel)
        main.add_widget(side)
        root.add_widget(main)

        self.status = Label(text="Tap a piece, then a destination square.", size_hint_y=None,
                            height=dp(24), color=(0.68, 0.76, 0.84, 1), font_size="12sp")
        root.add_widget(self.status)
        self.refresh()
        return root

    def make_button(self, text, callback, width=None):
        b = Button(text=text, size_hint_x=None if width else 1, width=width or 0,
                   size_hint_y=None, height=dp(40), font_size="11sp",
                   background_normal="", background_color=(0.19, 0.30, 0.38, 1),
                   color=(0.91, 0.97, 1, 1))
        b.bind(on_release=lambda *_: callback())
        return b

    def tap_square(self, sq):
        if self.selected is None:
            piece = self.board.piece_at(sq)
            if piece and piece.color == self.board.turn:
                self.selected = sq
                self.status.text = "Choose a destination square."
        else:
            move = chess.Move(self.selected, sq)
            if move not in self.board.legal_moves:
                # Handle promotion as a queen by default.
                candidate = chess.Move(self.selected, sq, promotion=chess.QUEEN)
                if candidate in self.board.legal_moves:
                    move = candidate
                else:
                    piece = self.board.piece_at(sq)
                    self.selected = sq if piece and piece.color == self.board.turn else None
                    self.refresh()
                    return
            self.board.push(move)
            self.positions.append(self.board.copy())
            self.sans.append(self.positions[-2].san(move))
            self.selected = None
            self.status.text = "Position updated."
        self.refresh()

    def refresh(self):
        for sq, btn in self.square_buttons:
            piece = self.board.piece_at(sq)
            btn.text = PIECES.get((piece.color, piece.piece_type), "") if piece else ""
            file_, rank = chess.square_file(sq), chess.square_rank(sq)
            base = LIGHT_SQ if (file_ + rank) % 2 else DARK_SQ
            if sq == self.selected:
                base = HIGHLIGHT
            btn.background_color = base
        self.history_label.text = self.format_history()
        self.update_eval_bar()

    def format_history(self):
        if not self.sans:
            return "No moves yet"
        lines = []
        for i in range(0, len(self.sans), 2):
            white = self.sans[i]
            black = self.sans[i + 1] if i + 1 < len(self.sans) else ""
            lines.append(f"{i//2 + 1:>2}.  {white:<8} {black}")
        return "\n".join(lines)

    def reset_board(self):
        self.board = chess.Board()
        self.positions = [self.board.copy()]
        self.sans = []
        self.selected = None
        self.analysis_label.text = "Starting position."
        self.eval_label.text = "EVALUATION  •  —"
        self.refresh()

    def prev_move(self):
        if len(self.positions) > 1:
            self.positions.pop()
            self.sans.pop()
            self.board = self.positions[-1].copy()
            self.selected = None
            self.refresh()

    def next_move(self):
        self.status.text = "Use PGN import to load a game, or make moves on the board."

    def import_pgn(self):
        content = TextInput(text="", hint_text="Paste a PGN game here...",
                            multiline=True, background_color=(0.08, 0.11, 0.16, 1),
                            foreground_color=(0.94, 0.97, 1, 1))
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        box.add_widget(content)
        buttons = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        popup = Popup(title="Import PGN", content=box, size_hint=(0.92, 0.82))
        def load(*_):
            try:
                game = chess.pgn.read_game(__import__("io").StringIO(content.text))
                if game is None:
                    raise ValueError("No valid PGN found.")
                self.board = game.board()
                self.positions = [self.board.copy()]
                self.sans = []
                for move in game.mainline_moves():
                    self.sans.append(self.board.san(move))
                    self.board.push(move)
                    self.positions.append(self.board.copy())
                self.board = self.positions[-1].copy()
                self.selected = None
                self.refresh()
                self.status.text = f"Imported {len(self.sans)} moves."
                popup.dismiss()
            except Exception as exc:
                self.status.text = f"PGN error: {exc}"
        buttons.add_widget(self.make_button("CANCEL", popup.dismiss))
        buttons.add_widget(self.make_button("LOAD GAME", load))
        box.add_widget(buttons)
        popup.open()

    def find_engine(self):
        candidates = [
            os.path.join(self.directory, "assets", "stockfish"),
            os.path.join(self.directory, "assets", "stockfish-arm64"),
            shutil.which("stockfish")
        ]
        for path in candidates:
            if path and os.path.isfile(path):
                try:
                    os.chmod(path, 0o755)
                except Exception:
                    pass
                return path
        return None

    def analyze(self):
        if self.engine_path is None:
            self.engine_path = self.find_engine()
        if not self.engine_path:
            self.analysis_label.text = (
                "Stockfish engine not found.\n\n"
                "Add an Android ARM64 Stockfish executable to assets/ "
                "and rebuild the APK. See README."
            )
            return
        self.analysis_label.text = "Analyzing…"
        board_copy = self.board.copy()
        threading.Thread(target=self._run_analysis, args=(board_copy,), daemon=True).start()

    def _run_analysis(self, board):
        try:
            engine = chess.engine.SimpleEngine.popen_uci(self.engine_path)
            try:
                info = engine.analyse(board, chess.engine.Limit(time=2.5), multipv=3)
            finally:
                engine.quit()
            lines = []
            for idx, item in enumerate(info):
                move = item["pv"][0]
                score = item["score"].pov(board.turn)
                score_text = score.score(mate_score=100000)
                if score.is_mate():
                    ev = f"M{score.mate()}"
                else:
                    ev = f"{score_text / 100:+.2f}"
                lines.append(f"{idx+1}. {board.san(move)}   {ev}")
            best = info[0]
            second = info[1] if len(info) > 1 else None
            gap = None
            if second:
                a = best["score"].pov(board.turn).score(mate_score=100000)
                b = second["score"].pov(board.turn).score(mate_score=100000)
                gap = a - b
            result = "\n".join(lines)
            if gap is not None and gap >= 150:
                result += "\n\nStandout candidate: best move is clearly ahead."
            cp = best["score"].pov(board.turn).score(mate_score=100000)
            Clock.schedule_once(lambda dt: self.show_analysis(result, cp), 0)
        except Exception as exc:
            Clock.schedule_once(lambda dt: self.show_analysis(f"Engine error: {exc}", None), 0)

    def show_analysis(self, text, cp):
        self.analysis_label.text = text
        if cp is not None:
            self.eval_label.text = f"EVALUATION  •  {cp/100:+.2f}"
            self.update_eval_bar(cp)

    def brilliant_check(self):
        self.analysis_label.text = (
            "Brilliant-move detection is experimental.\n\n"
            "The current analyzer compares the top engine candidates. "
            "A large gap can identify a standout move, but it does not "
            "reproduce Chess.com's proprietary Brilliant classification."
        )
        self.analyze()

    def update_eval_bar(self, *_):
        if not hasattr(self, "eval_bg"):
            return
        self.eval_bg.pos = self.eval_bar.pos
        self.eval_bg.size = self.eval_bar.size
        # Neutral split until engine analysis provides a score.
        self.eval_white.pos = self.eval_bar.pos
        self.eval_white.size = (self.eval_bar.width, self.eval_bar.height * 0.5)


if __name__ == "__main__":
    ChessApp().run()
