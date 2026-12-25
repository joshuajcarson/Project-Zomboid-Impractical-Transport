"""Pictures of the running game, no human needed (left open by `smoke_test.py play --keep`). Needs Pillow and a visible, unlocked desktop.
  python scripts/shoot.py shot <out.png>
  python scripts/shoot.py burst <out folder> <n> [fps]        numbered pictures (8 fps unless told otherwise)
  python scripts/shoot.py sheet <folder> <out.png> [columns]  the middle of every picture of a burst, where the rider is, on one sheet
  python scripts/shoot.py gif <folder> <out.gif> [fps]
The game paints white while other windows cover it, so its window is raised to the front (topmost) and let go afterwards."""
import contextlib, ctypes, pathlib, sys, time
from ctypes import wintypes
from PIL import Image, ImageGrab

u = ctypes.windll.user32
u.FindWindowW.restype = wintypes.HWND
HWND_TOPMOST, HWND_NOTOPMOST, SWP_NOMOVE_NOSIZE = -1, -2, 3
SW_MINIMIZE, SW_RESTORE, VK_ALT = 6, 9, 0x12


def window(): return u.FindWindowW(None, "Project Zomboid") or sys.exit("no 'Project Zomboid' window (is the game running?)")


def to_front(h):
    u.keybd_event(VK_ALT, 0, 0, 0); u.keybd_event(VK_ALT, 0, 2, 0)      # a tap of Alt lets SetForegroundWindow through
    u.ShowWindow(h, SW_RESTORE); u.SetForegroundWindow(h)


def raise_window():
    """Windows can refuse this for some minutes after somebody used another program. Then wait: a key pressed now would go to that program."""
    h, deadline = window(), time.time() + 300
    if u.GetForegroundWindow() != h: to_front(h); time.sleep(1.5)      # its tap of Alt only once: it lands in their program
    while u.GetForegroundWindow() != h and time.time() < deadline: u.SetForegroundWindow(h); time.sleep(1.5)
    return h if u.GetForegroundWindow() == h else sys.exit("FAIL another window stays in front of the game: leave the PC alone during the test")


@contextlib.contextmanager
def on_top():
    h = raise_window(); u.SetWindowPos(h, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE_NOSIZE)
    try: yield h
    finally: u.SetWindowPos(h, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE_NOSIZE)


def grab(h):
    r, corner = wintypes.RECT(), wintypes.POINT(0, 0)
    u.GetClientRect(h, ctypes.byref(r)); u.ClientToScreen(h, ctypes.byref(corner))
    picture = lambda: ImageGrab.grab(bbox=(corner.x, corner.y, corner.x + r.right, corner.y + r.bottom), all_screens=True)
    image = picture()
    if image.convert("L").resize((1, 1)).getpixel((0, 0)) > 250:      # solid white: the window lost its repaint, minimising and restoring it brings it back
        u.ShowWindow(h, SW_MINIMIZE); time.sleep(1); to_front(h); time.sleep(2.5); image = picture()
    return image


def shot(out):
    out = pathlib.Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    with on_top() as h: grab(h).save(out)
    return out


def burst(folder, n, fps=8):
    folder = pathlib.Path(folder); folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("[0-9][0-9][0-9].png"): old.unlink()
    pictures = []      # saved afterwards: saving takes longer than a picture may
    with on_top() as h:
        start = time.time()
        for i in range(n): time.sleep(max(0, start + i / fps - time.time())); pictures.append(grab(h))
        took = time.time() - start
    if took > 1.2 * n / fps: print(f"only {n / took:.1f} pictures a second instead of {fps}: a GIF of this plays too fast")
    for i, picture in enumerate(pictures): picture.save(folder / f"{i:03d}.png")
    return folder


def sheet(pictures, out, columns=4, half=230):
    """half: how many pixels left and right of the rider to keep."""
    size = (240, 320); pictures = list(pictures); page = Image.new("RGB", (size[0] * columns, size[1] * -(-len(pictures) // columns)))
    for i, f in enumerate(pictures):
        image = Image.open(f); x, y, tall = image.width // 2, image.height // 2, half * size[1] // size[0]
        page.paste(image.crop((x - half, y - tall, x + half, y + tall)).resize(size), (i % columns * size[0], i // columns * size[1]))
    page.save(out); print("sheet", out)


def gif(folder, out, fps=8, half=None):
    """half: keep only this many pixels around the rider, for a clip small enough to send."""
    frames = [Image.open(f).convert("RGB") for f in sorted(pathlib.Path(folder).glob("[0-9][0-9][0-9].png"))]
    if half: x, y = frames[0].width // 2, max(half, min(frames[0].height - half, frames[0].height // 2 - half // 6)); frames = [f.crop((x - half, y - half, x + half, y + half)).resize((360, 360)) for f in frames]
    frames = [f.convert("P", palette=Image.ADAPTIVE) for f in frames]
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(1000 / fps), loop=0)


def film(folder, pictures, fps, columns=6, half=None, sheet_half=230):
    """A burst with its contact sheet and GIF beside the folder."""
    folder = pathlib.Path(folder); burst(folder, pictures, fps)
    sheet(sorted(folder.glob("*.png")), folder.with_suffix(".png"), columns, sheet_half); gif(folder, folder.with_suffix(".gif"), fps, half)


if __name__ == "__main__":
    command, *args = sys.argv[1:] or [""]
    if command == "shot": shot(*args)
    elif command == "burst": burst(args[0], *map(int, args[1:]))
    elif command == "sheet": sheet(sorted(pathlib.Path(args[0]).glob("*.png")), args[1], *map(int, args[2:]))
    elif command == "gif": gif(args[0], args[1], *map(int, args[2:]))
    else: print(__doc__)
