"""Draws a friendly round countdown timer on a finished video (for the toothbrushing song and other timed videos).

Usage (from the WanGP folder):
    python obi_shorts/tools/add_timer.py in.mp4 out.mp4 --end 137.5 [--seconds 120] [--parts 4] [--count 5]

--end      when the timer runs out, in seconds into the video (for the toothbrushing song: when "done!" is sung)
--seconds  how long it runs; it appears exactly this long before --end
--parts    the ring is split into this many colored parts (4 = top, bottom, back and front teeth)
--count    the last seconds are shown as big numbers inside the ring

The ring sits in the top-right corner and empties clockwise. The sound is copied unchanged.
"""
import argparse
import os
import shutil
import subprocess
import sys

COLORS = [(255, 92, 92), (255, 190, 40), (90, 200, 90), (60, 165, 245), (180, 100, 220), (255, 130, 190)]
OUTLINE = (40, 30, 80)
SIZE, FPS, SS = 230, 15, 2      # pixels at 1080p, redraws per second, supersampling for smooth edges


def tool(name):
    local = os.path.join("ffmpeg_bins", name + (".exe" if os.name == "nt" else ""))
    return local if os.path.isfile(local) else (shutil.which(name) or sys.exit(f"{name} not found"))


def load_font(size):
    from PIL import ImageFont
    for name in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_tooth(draw, cx, cy, s):
    """A simple smiling white tooth, drawn from circles so it needs no picture file."""
    for grow, color in ((s * 0.09, OUTLINE), (0, (255, 255, 255))):
        for x, y, rx, ry in ((-0.24, -0.22, 0.30, 0.30), (0.24, -0.22, 0.30, 0.30), (0, -0.02, 0.46, 0.34),
                             (-0.25, 0.30, 0.17, 0.34), (0.25, 0.30, 0.17, 0.34)):
            draw.ellipse((cx + x * s - rx * s - grow, cy + y * s - ry * s - grow,
                          cx + x * s + rx * s + grow, cy + y * s + ry * s + grow), fill=color)
    for x in (-0.18, 0.18):
        draw.ellipse((cx + x * s - s * 0.06, cy - s * 0.17, cx + x * s + s * 0.06, cy - s * 0.03), fill=OUTLINE)
    draw.arc((cx - s * 0.17, cy - s * 0.12, cx + s * 0.17, cy + s * 0.18), 20, 160, fill=OUTLINE, width=max(2, int(s * 0.06)))


def frame(left, seconds, parts, count, font):
    """The timer with `left` seconds to go."""
    from PIL import Image, ImageDraw
    n = SIZE * SS
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((0, 0, n - 1, n - 1), fill=OUTLINE)
    edge, width = 7 * SS, 30 * SS
    ring = (edge, edge, n - 1 - edge, n - 1 - edge)
    draw.ellipse(ring, fill=(225, 225, 235))
    done = 360 * (1 - left / seconds)
    for k in range(parts):
        a, b = max(done, k * 360 / parts), (k + 1) * 360 / parts
        if b - a > 0.01:
            draw.pieslice(ring, a - 90, b - 90, fill=COLORS[k % len(COLORS)])
    inner = edge + width
    draw.ellipse((inner, inner, n - 1 - inner, n - 1 - inner), fill=(190, 232, 255), outline=OUTLINE, width=5 * SS)
    number = int(-(-left // 1))
    if 0 < number <= count:
        box = draw.textbbox((0, 0), str(number), font=font, stroke_width=5 * SS)
        draw.text(((n - box[0] - box[2]) / 2, (n - box[1] - box[3]) / 2), str(number), font=font,
                  fill=(255, 214, 10), stroke_width=5 * SS, stroke_fill=OUTLINE)
    else:
        draw_tooth(draw, n / 2, n / 2, n * 0.34)
    return img.resize((SIZE, SIZE), Image.LANCZOS)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video")
    parser.add_argument("out")
    parser.add_argument("--end", type=float, required=True)
    parser.add_argument("--seconds", type=float, default=120)
    parser.add_argument("--parts", type=int, default=4)
    parser.add_argument("--count", type=int, default=5)
    args = parser.parse_args()
    if os.path.abspath(args.video) == os.path.abspath(args.out):
        sys.exit("Write to a new file: the input and output are the same")
    start = args.end - args.seconds
    length = float(subprocess.run([tool("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                   args.video], capture_output=True, text=True).stdout)
    if start < 0 or args.end > length:
        sys.exit(f"The timer would run from {start:.2f} to {args.end:.2f} s, but the video is {length:.2f} s long")

    font = load_font(118 * SS)
    cmd = [tool("ffmpeg"), "-y", "-v", "error", "-i", args.video,
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{SIZE}x{SIZE}", "-r", str(FPS), "-i", "-",
           "-filter_complex", f"[1:v]setpts=PTS+{start:.3f}/TB[t];[0:v][t]overlay=x=W-w-40:y=40:eof_action=pass[v]",
           "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "copy", "-movflags", "+faststart", args.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(round(args.seconds * FPS)):
            ff.stdin.write(frame(args.seconds - i / FPS, args.seconds, args.parts, args.count, font).tobytes())
        ff.stdin.close()
    except BrokenPipeError:
        pass
    if ff.wait():
        sys.exit("ffmpeg failed")
    print(f"Timer from {start:.2f} to {args.end:.2f} s ({args.seconds:g} s) written to {args.out}")


if __name__ == "__main__":
    main()
