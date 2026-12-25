"""Join finished Obi song videos into one compilation.

Each finished video ends with the goodbye card (cards/obi_outro.mp4, 7.936 s). This cuts the card off every video
but the last, joins them with short dissolves (picture and sound), and prints YouTube chapter times. 8 Mbps keeps a 30-minute 1080p file under the 2 GB GitHub limit.

    python obi_shorts/tools/song_compilation.py out.mp4 a.mp4 "Song A" b.mp4 "Song B" ...
"""
import subprocess, sys

OUTRO, X = 7.936, 0.5


def probe(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", f]))


def main():
    out, pairs = sys.argv[1], sys.argv[2:]
    files, names = pairs[0::2], pairs[1::2]
    lens = [probe(f) - OUTRO for f in files[:-1]] + [probe(files[-1])]
    inp, fc = [], []
    for i, (f, l) in enumerate(zip(files, lens)):
        inp += ["-i", f]
        fc.append(f"[{i}:v]trim=0:{l:.3f},setpts=PTS-STARTPTS,fps=30,scale=1920:1080,format=yuv420p[v{i}];"
                  f"[{i}:a]atrim=0:{l:.3f},asetpts=PTS-STARTPTS,aresample=48000[a{i}]")
    v, a, t, starts = "v0", "a0", lens[0], [0.0]
    for i in range(1, len(files)):
        off = t - X
        starts.append(off)
        fc.append(f"[{v}][v{i}]xfade=transition=fade:duration={X}:offset={off:.3f}[vx{i}];"
                  f"[{a}][a{i}]acrossfade=d={X}[ax{i}]")
        v, a, t = f"vx{i}", f"ax{i}", off + lens[i]
    subprocess.run(["ffmpeg", "-v", "error", "-stats", "-y", *inp, "-filter_complex", ";".join(fc),
                    "-map", f"[{v}]", "-map", f"[{a}]", "-c:v", "libx264", "-preset", "fast", "-b:v", "8000k", "-maxrate", "11000k", "-bufsize", "16000k",
                    "-g", "60", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    print("\nChapters:")
    for s, n in zip(starts, names):
        print(f"{int(s // 60)}:{int(s % 60):02d} {n}")
    print(f"Length {int(t // 60)}:{int(t % 60):02d}")


if __name__ == "__main__":
    main()
