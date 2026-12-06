"""Drive a real interactive Claude Code session through a pseudo-terminal.

The scenario runner (runner.py) plays headless sessions (`claude -p`). The
final round is a normal interactive session, so this module starts `claude`
the way ./try-plugin does, inside a pseudo-terminal, keeps a picture of the
screen, types prompts and answers dialogs the way a person would.

Standard library only. macOS and Linux.
"""
import fcntl
import os
import pty
import re
import select
import signal
import struct
import termios
import time

ROWS, COLS = 50, 160


class Screen:
    """A very small terminal: enough of the escape codes Claude Code's screen
    uses to know what text is where. Colours are not kept, except that text
    printed in red is remembered (a refusal is shown in red)."""

    def __init__(self, rows=ROWS, cols=COLS):
        self.rows, self.cols = rows, cols
        self.grid = [[" "] * cols for _ in range(rows)]
        self.r = self.c = 0
        self.red = False
        self.red_text = []           # runs of text printed in red, in order
        self.history = []            # lines that scrolled off the top
        self.all_text = []           # every printable run, in order printed
        self._run = []
        self._pending = ""

    def _flush_run(self):
        if self._run:
            text = "".join(self._run)
            self.all_text.append(text)
            if self.red:
                self.red_text.append(text)
            self._run = []

    def _scroll(self):
        self.history.append("".join(self.grid[0]).rstrip())
        del self.grid[0]
        self.grid.append([" "] * self.cols)

    def _put(self, ch):
        if self.c >= self.cols:
            self.c = 0
            self._newline()
        self.grid[self.r][self.c] = ch
        self.c += 1
        self._run.append(ch)

    def _newline(self):
        if self.r >= self.rows - 1:
            self._scroll()
        else:
            self.r += 1

    def _sgr(self, params):
        nums = [int(p) if p.isdigit() else 0 for p in (params.split(";") if params else ["0"])]
        i = 0
        while i < len(nums):
            n = nums[i]
            if n == 0 or n == 39:
                self.red = False
            elif n in (31, 91):
                self.red = True
            elif 30 <= n <= 37 or 90 <= n <= 97:
                self.red = False
            elif n == 38 and i + 1 < len(nums):
                if nums[i + 1] == 5 and i + 2 < len(nums):
                    self.red = nums[i + 2] in (1, 9, 160, 196, 197, 203, 204, 210, 211)
                    i += 2
                elif nums[i + 1] == 2 and i + 4 < len(nums):
                    r, g, b = nums[i + 2], nums[i + 3], nums[i + 4]
                    self.red = r > 170 and g < 140 and b < 150 and r - max(g, b) > 60
                    i += 4
            elif n == 48 and i + 1 < len(nums):        # a background colour: skip its numbers
                i += 2 if nums[i + 1] == 5 else 4
            i += 1

    def feed(self, text):
        text = self._pending + text
        self._pending = ""
        cut = text.rfind("\x1b")          # an escape code cut in two by the read: keep it for the next one
        if cut != -1 and not re.match(r"\x1b(\[[0-9;?<>=]*[@-~]|\][^\x07\x1b]*(\x07|\x1b\\)|[^\[\]])", text[cut:]):
            text, self._pending = text[:cut], text[cut:]
        i, n = 0, len(text)
        while i < n:
            ch = text[i]
            if ch == "\x1b":
                self._flush_run()
                m = re.compile(r"\x1b\[([0-9;?<>=]*)([@-~])").match(text, i)
                if m:
                    self._csi(m.group(1), m.group(2))
                    i = m.end()
                    continue
                m = re.compile(r"\x1b\][^\x07\x1b]*(\x07|\x1b\\)").match(text, i)   # a title or a link
                if m:
                    i = m.end()
                    continue
                i += 3 if text[i + 1:i + 2] in "()*+#%" else 2    # a character-set choice has one more letter
                continue
            if ch == "\r":
                self._flush_run()
                self.c = 0
            elif ch == "\n":
                self._flush_run()
                self._newline()
            elif ch == "\b":
                self.c = max(0, self.c - 1)
            elif ch == "\t":
                self.c = min(self.cols - 1, (self.c // 8 + 1) * 8)
            elif ch >= " ":
                self._put(ch)
            i += 1
        self._flush_run()

    def _csi(self, params, final):
        if params.startswith(("?", ">", "<", "=")):
            return
        nums = [int(p) if p.isdigit() else 0 for p in params.split(";")] if params else []
        first = nums[0] if nums and nums[0] else 1
        if final == "m":
            self._sgr(params)
        elif final == "A":
            self.r = max(0, self.r - first)
        elif final == "B":
            self.r = min(self.rows - 1, self.r + first)
        elif final == "C":
            self.c = min(self.cols - 1, self.c + first)
        elif final == "D":
            self.c = max(0, self.c - first)
        elif final == "E":
            self.r, self.c = min(self.rows - 1, self.r + first), 0
        elif final == "F":
            self.r, self.c = max(0, self.r - first), 0
        elif final == "G":
            self.c = min(self.cols - 1, first - 1)
        elif final in "Hf":
            row = nums[0] if nums and nums[0] else 1
            col = nums[1] if len(nums) > 1 and nums[1] else 1
            self.r, self.c = min(self.rows - 1, row - 1), min(self.cols - 1, col - 1)
        elif final == "J":
            mode = nums[0] if nums else 0
            if mode == 0:
                self.grid[self.r][self.c:] = [" "] * (self.cols - self.c)
                for row in range(self.r + 1, self.rows):
                    self.grid[row] = [" "] * self.cols
            elif mode == 1:
                for row in range(0, self.r):
                    self.grid[row] = [" "] * self.cols
                self.grid[self.r][:self.c + 1] = [" "] * (self.c + 1)
            else:
                for row in range(self.rows):
                    self.grid[row] = [" "] * self.cols
                if mode == 3:
                    self.history = []
        elif final == "K":
            mode = nums[0] if nums else 0
            if mode == 0:
                self.grid[self.r][self.c:] = [" "] * (self.cols - self.c)
            elif mode == 1:
                self.grid[self.r][:self.c + 1] = [" "] * (self.c + 1)
            else:
                self.grid[self.r] = [" "] * self.cols
        elif final == "S":
            for _ in range(first):
                self._scroll()

    def lines(self):
        return ["".join(row).rstrip() for row in self.grid]

    def text(self):
        """What is on the screen now."""
        return "\n".join(line for line in self.lines()).strip("\n")

    def everything(self):
        """Lines that scrolled away plus the screen."""
        return "\n".join(self.history + self.lines()).strip("\n")


def squash(text):
    """Text with box-drawing and runs of white space reduced to single spaces,
    so a sentence wrapped over several screen lines can be searched for."""
    return re.sub(r"[\s│╭╮╰╯─┃┏┓┗┛━⎿]+", " ", text)


class Session:
    """One interactive `claude` process in a pseudo-terminal."""

    def __init__(self, cwd, args, env=None, rows=ROWS, cols=COLS, log=None):
        self.screen = Screen(rows, cols)
        self.raw = []
        self.log = log
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir(cwd)
            full = dict(os.environ)
            full.update(env or {})
            full["TERM"] = "xterm-256color"
            full.pop("NO_COLOR", None)
            os.execvpe(args[0], args, full)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        self.decoder = __import__("codecs").getincrementaldecoder("utf-8")("replace")

    def pump(self, seconds=0.2):
        """Read what the program printed for up to this long."""
        end = time.time() + seconds
        while True:
            left = end - time.time()
            if left <= 0:
                break
            try:
                ready, _, _ = select.select([self.fd], [], [], left)
            except (OSError, ValueError):
                break
            if not ready:
                break
            try:
                data = os.read(self.fd, 65536)
            except OSError:
                break
            if not data:
                break
            text = self.decoder.decode(data)
            self.raw.append(text)
            # answer the two questions a program may ask its terminal
            if "\x1b[6n" in text:
                os.write(self.fd, ("\x1b[%d;%dR" % (self.screen.r + 1, self.screen.c + 1)).encode())
            if "\x1b[c" in text or "\x1b[0c" in text:
                os.write(self.fd, b"\x1b[?62;c")
            self.screen.feed(text)

    def wait_for(self, pattern, timeout=60, on_screen=True):
        """Wait until the pattern shows. Returns the match or None."""
        rx = re.compile(pattern, re.I | re.S)
        end = time.time() + timeout
        while time.time() < end:
            self.pump(0.3)
            hay = squash(self.screen.text() if on_screen else self.screen.everything())
            m = rx.search(hay)
            if m:
                return m
        return None

    def wait_quiet(self, quiet=3.0, timeout=180, busy=r"esc to interrupt"):
        """Wait until the screen has stopped changing and shows no 'working' line."""
        end = time.time() + timeout
        last, since = None, time.time()
        while time.time() < end:
            self.pump(0.3)
            now = self.screen.text()
            if now != last:
                last, since = now, time.time()
            elif time.time() - since >= quiet and not re.search(busy, now, re.I):
                return True
        return False

    def type(self, text, pause=0.01):
        """Type like a person: a few characters at a time."""
        for i in range(0, len(text), 8):
            os.write(self.fd, text[i:i + 8].encode())
            time.sleep(pause)
        self.pump(0.3)

    def key(self, name):
        keys = {"enter": "\r", "esc": "\x1b", "up": "\x1b[A", "down": "\x1b[B", "tab": "\t",
                "shift-tab": "\x1b[Z", "ctrl-c": "\x03", "ctrl-d": "\x04"}
        os.write(self.fd, keys[name].encode())
        self.pump(0.4)

    def close(self):
        """End the session. Never waits without a limit."""
        if self.log:
            with open(self.log, "w", encoding="utf-8") as f:
                f.write(self.screen.everything())
        for sig, wait in ((None, 1.5), (signal.SIGTERM, 3), (signal.SIGKILL, 3)):
            try:
                if sig is None:
                    os.write(self.fd, b"\x03")
                    time.sleep(0.3)
                    os.write(self.fd, b"\x03")
                else:
                    os.kill(self.pid, sig)
            except OSError:
                pass
            end = time.time() + wait
            while time.time() < end:
                try:
                    pid, _ = os.waitpid(self.pid, os.WNOHANG)
                except OSError:
                    pid = self.pid
                if pid:
                    try:
                        os.close(self.fd)
                    except OSError:
                        pass
                    return
                self.pump(0.1)
        try:
            os.close(self.fd)
        except OSError:
            pass
