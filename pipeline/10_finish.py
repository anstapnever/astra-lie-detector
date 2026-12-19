# Step 10. Loudness to -17 LUFS, mux picture + sound, check the result, make a contact sheet.
#   python 10_finish.py <project> [output name]      -> <name>.mp4 (default: lie_detector.mp4) + contact.jpg
import json, re, subprocess, sys
from config import load

P = load()
name = sys.argv[2] if len(sys.argv) > 2 else 'lie_detector'
out = P.path(name + '.mp4')


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


# two-pass loudnorm, so the level lands on target
m = run(['ffmpeg', '-hide_banner', '-i', P.path('mix_raw.wav'), '-af', 'loudnorm=I=-17:TP=-1.5:LRA=11:print_format=json',
         '-f', 'null', '-']).stderr
j = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
af = (f"loudnorm=I=-17:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
      f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
run(['ffmpeg', '-v', 'error', '-y', '-i', P.path('mix_raw.wav'), '-af', af, '-ar', '48000', P.path('mix.wav')])
run(['ffmpeg', '-v', 'error', '-y', '-i', P.path('silent.mp4'), '-i', P.path('mix.wav'), '-map', '0:v', '-map', '1:a',
     '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out])

probe = json.loads(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size:stream=codec_type,width,height,r_frame_rate',
                        '-of', 'json', out]).stdout)
v = next(s for s in probe['streams'] if s['codec_type'] == 'video')
e = run(['ffmpeg', '-hide_banner', '-i', out, '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr
I = re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]
pk = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)[-1]
dur = float(probe['format']['duration'])
print(f'{out}\n  {v["width"]}x{v["height"]} {v["r_frame_rate"]} fps, {dur:.2f} s (planned {P.dur} s), '
      f'{int(probe["format"]["size"]) / 1e6:.1f} MB, loudness {I} LUFS, true peak {pk} dBFS')
ok = v['width'] == 1920 and v['height'] == 1080 and abs(dur - P.dur) < 0.15 and abs(float(I) + 17) < 1.0
run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-vf', 'fps=1,scale=480:-1,tile=5x8', '-frames:v', '1', P.path('contact.jpg')])
print('  contact.jpg = one frame per second. Look at it before you call the video done.')
print('  CHECK OK' if ok else '  CHECK FAILED: size, length or loudness is off')
